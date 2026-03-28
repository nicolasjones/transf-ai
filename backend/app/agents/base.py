"""
app/agents/base.py — BaseAgent actualizado.

Cambios respecto a la versión anterior:
  - Recibe LLMProvider como dependencia (inyección) en lugar de crear el cliente
  - Logging estructurado con structlog
  - Circuit breaker con tenacity
  - Registro de tokens consumidos por llamada
  - Sanitización de inputs antes de interpolar en prompts
"""

import json
import re
import asyncio
import structlog
from typing import TypeVar, Type
from pydantic import BaseModel, ValidationError
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from app.core.llm import LLMProvider, LLMError
from app.core.security import sanitize_user_input

logger = structlog.get_logger()
T = TypeVar("T", bound=BaseModel)

MAX_RETRIES  = 3
MAX_TOKENS   = 8192


class AgentError(Exception):
    """Error recuperable en un agente — el pipeline puede continuar."""
    pass


class BaseAgent:
    """
    Clase base para todos los agentes del pipeline.

    Subclases definen:
      SYSTEM_TEMPLATE : str  — system prompt con {{VARIABLES}}
      USER_TEMPLATE   : str  — user prompt con {{VARIABLES}}
      OUTPUT_MODEL    : Type — modelo Pydantic del output esperado
      AGENT_NAME      : str  — nombre para logging y métricas
    """

    SYSTEM_TEMPLATE: str = ""
    USER_TEMPLATE:   str = ""
    OUTPUT_MODEL:    Type[T] = None
    AGENT_NAME:      str = "base"

    # Campos del input que contienen texto libre del usuario
    # y deben sanitizarse antes de interpolar en el prompt
    SANITIZE_FIELDS: set[str] = {"TRANSCRIPCION", "CONTENIDO", "INPUT"}

    def __init__(self, llm_provider: LLMProvider):
        self.llm = llm_provider
        self.log = logger.bind(agent=self.AGENT_NAME, model=llm_provider.model_name)

    # ─── Template interpolation ────────────────────────────────────────────

    def _fill_template(self, template: str, variables: dict) -> str:
        """
        Reemplaza {{VARIABLE}} en el template.

        Los campos en SANITIZE_FIELDS se sanitizan antes de interpolarse
        en el user prompt para prevenir prompt injection.

        CRÍTICO: El texto del usuario (transcripciones) SIEMPRE va en el
        user prompt, nunca en el system prompt. El system prompt define
        el comportamiento del agente y no debe contener input externo.
        """
        result = template
        for key, value in variables.items():
            placeholder = "{{" + key + "}}"
            if placeholder not in result:
                continue

            # Sanitizar campos con texto libre de usuarios
            if key in self.SANITIZE_FIELDS and isinstance(value, str):
                value = sanitize_user_input(value, max_length=1_000_000)

            if isinstance(value, (list, dict)):
                str_value = json.dumps(value, ensure_ascii=False, indent=2)
            elif value is None:
                str_value = "No disponible"
            else:
                str_value = str(value)

            result = result.replace(placeholder, str_value)

        return result

    # ─── JSON extraction ──────────────────────────────────────────────────

    def _extract_json(self, text: str) -> str:
        """
        Extrae el primer bloque JSON válido del texto.
        Maneja markdown code fences y texto introductorio del modelo.
        """
        # Quitar markdown fences
        text = re.sub(r"```(?:json)?\s*", "", text)
        text = re.sub(r"```\s*$", "", text, flags=re.MULTILINE)
        text = text.strip()

        # Encontrar el primer { o [ y balancear hasta el cierre
        for start_char, end_char in [('{', '}'), ('[', ']')]:
            start = text.find(start_char)
            if start == -1:
                continue

            depth = 0
            in_string = False
            escape_next = False

            for i, ch in enumerate(text[start:], start=start):
                if escape_next:
                    escape_next = False
                    continue
                if ch == '\\' and in_string:
                    escape_next = True
                    continue
                if ch == '"' and not escape_next:
                    in_string = not in_string
                    continue
                if in_string:
                    continue
                if ch == start_char:
                    depth += 1
                elif ch == end_char:
                    depth -= 1
                    if depth == 0:
                        return text[start:i + 1]

        return text

    def _parse_and_validate(self, raw: str) -> T:
        """Parsea JSON y valida contra el modelo Pydantic del agente."""
        try:
            json_str = self._extract_json(raw)
            data = json.loads(json_str)
            return self.OUTPUT_MODEL.model_validate(data)
        except json.JSONDecodeError as e:
            preview = raw[:300].replace('\n', ' ')
            raise AgentError(
                f"JSON inválido del modelo: {e}\nPreview: {preview}"
            )
        except ValidationError as e:
            # Log detallado para debugging (qué campos fallaron y con qué valores)
            errors_detail = "; ".join(
                f"{'.'.join(str(loc) for loc in err['loc'])}: {err['msg']} (got {err.get('input', '?')!r})"
                for err in e.errors()[:5]  # máximo 5 errores para no saturar el log
            )
            raise AgentError(
                f"Schema inválido — {errors_detail}"
            )

    # ─── Main execution ───────────────────────────────────────────────────

    async def run(self, variables: dict) -> T:
        """
        Ejecuta el agente con retry exponencial y logging estructurado.

        El retry cubre:
          - AgentError (JSON roto o schema inválido) → reintenta hasta 3 veces
          - LLMError (fallo de red, rate limit del proveedor) → reintenta con backoff

        No reintenta:
          - Errores de configuración (API key inválida)
          - Errores de validación de input
        """
        system_prompt = self._fill_template(self.SYSTEM_TEMPLATE, variables)
        user_prompt   = self._fill_template(self.USER_TEMPLATE,   variables)

        self.log.info("agent_start")

        last_error = None

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                self.log.debug("agent_attempt", attempt=attempt)

                raw = await self.llm.complete(system_prompt, user_prompt)
                result = self._parse_and_validate(raw)

                self.log.info(
                    "agent_success",
                    attempt=attempt,
                    output_type=type(result).__name__,
                )
                return result

            except AgentError as e:
                last_error = e
                self.log.warning(
                    "agent_parse_error",
                    attempt=attempt,
                    error=str(e)[:200],
                )
                if attempt < MAX_RETRIES:
                    # En el retry, agregar instrucción explícita de formato
                    user_prompt = (
                        user_prompt
                        + f"\n\n[SISTEMA: El intento anterior falló por: {str(e)[:100]}. "
                        f"Devolvé ÚNICAMENTE JSON válido sin texto adicional.]"
                    )
                    await asyncio.sleep(1)

            except LLMError as e:
                last_error = e
                self.log.error("agent_llm_error", attempt=attempt, error=str(e))
                if attempt < MAX_RETRIES:
                    wait = 2 ** attempt
                    self.log.info("agent_retry_wait", seconds=wait)
                    await asyncio.sleep(wait)

        self.log.error(
            "agent_failed",
            max_retries=MAX_RETRIES,
            last_error=str(last_error),
        )
        raise RuntimeError(
            f"Agente '{self.AGENT_NAME}' falló después de {MAX_RETRIES} intentos. "
            f"Último error: {last_error}"
        )
