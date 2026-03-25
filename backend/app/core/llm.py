"""
app/core/llm.py — Abstracción del proveedor LLM.

Patrón: LLMProvider es la interfaz. GroqProvider y ClaudeProvider son
las implementaciones. El pipeline solo conoce la interfaz.

Selección por variable de entorno:
  LLM_PROVIDER=groq      → GroqProvider (dev, $0)
  LLM_PROVIDER=anthropic → ClaudeProvider (prod, ~$0.50/proyecto)
  Sin variable            → ClaudeProvider (default seguro)
"""

import os
import time
import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """
    Interfaz abstracta. El pipeline solo llama a complete().
    Nunca instanciar directamente — usar get_llm_provider().
    """

    @abstractmethod
    async def complete(self, system: str, user: str) -> str:
        """
        Envía un prompt al modelo y devuelve el texto de la respuesta.
        
        Args:
            system: System prompt del agente
            user: User prompt con las variables ya interpoladas
            
        Returns:
            Texto raw de la respuesta (se espera JSON válido)
            
        Raises:
            LLMError: Si el modelo falla o devuelve respuesta inválida
        """
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Nombre del modelo para logging y métricas."""
        ...

    @property
    def supports_json_mode(self) -> bool:
        """Si el modelo soporta JSON mode nativo."""
        return False


class LLMError(Exception):
    """Error en la llamada al LLM. Incluye el proveedor y el modelo."""
    def __init__(self, message: str, provider: str, model: str):
        super().__init__(f"[{provider}/{model}] {message}")
        self.provider = provider
        self.model = model


# ─── GROQ PROVIDER ────────────────────────────────────────────────────────────

class GroqProvider(LLMProvider):
    """
    Proveedor para desarrollo. Llama a Groq API con Llama 3.3 70B.
    Free tier generoso, sin tarjeta de crédito requerida.
    
    Limitaciones vs Claude:
    - Outputs menos precisos en español técnico
    - Sin JSON mode nativo (usamos el propio sistema de retry)
    - Ventana de contexto menor (128k vs 200k tokens)
    
    Cuándo usar en producción:
    - Agentes mecánicos (Validador, Gaps, Artefactos) → ahorra 40-60% de costo
    """

    DEFAULT_MODEL = "llama-3.3-70b-versatile"

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self._api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self._api_key:
            raise ValueError("GROQ_API_KEY no está configurada")
        self._model = model or self.DEFAULT_MODEL

    @property
    def model_name(self) -> str:
        return self._model

    async def complete(self, system: str, user: str) -> str:
        import asyncio
        from groq import AsyncGroq

        client = AsyncGroq(api_key=self._api_key)

        start = time.time()
        try:
            response = await client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                max_tokens=8192,
                temperature=0.1,  # Bajo para outputs más determinísticos
            )

            elapsed = time.time() - start
            content = response.choices[0].message.content

            logger.debug(
                "groq_completion",
                extra={
                    "model": self._model,
                    "elapsed_ms": int(elapsed * 1000),
                    "input_tokens": response.usage.prompt_tokens,
                    "output_tokens": response.usage.completion_tokens,
                }
            )

            return content

        except Exception as e:
            raise LLMError(str(e), "groq", self._model) from e


# ─── CLAUDE PROVIDER ──────────────────────────────────────────────────────────

class ClaudeProvider(LLMProvider):
    """
    Proveedor para producción. Usa Claude Sonnet para la mayoría de agentes.
    
    Ventajas sobre Groq para este caso:
    - 200k tokens de contexto (transcripciones largas sin chunking)
    - Mejor razonamiento en español técnico
    - JSON más consistente en outputs complejos
    """

    DEFAULT_MODEL = "claude-sonnet-4-20250514"

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self._api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self._api_key:
            raise ValueError("ANTHROPIC_API_KEY no está configurada")
        self._model = model or self.DEFAULT_MODEL

    @property
    def model_name(self) -> str:
        return self._model

    async def complete(self, system: str, user: str) -> str:
        import asyncio
        import anthropic

        client = anthropic.AsyncAnthropic(api_key=self._api_key)

        start = time.time()
        try:
            response = await client.messages.create(
                model=self._model,
                max_tokens=8192,
                system=system,
                messages=[{"role": "user", "content": user}],
            )

            elapsed = time.time() - start
            content = response.content[0].text

            # Registrar tokens para el budget tracker
            from app.core.security import budget_tracker
            total_tokens = (
                response.usage.input_tokens + response.usage.output_tokens
            )
            budget_tracker.register_usage(total_tokens)

            logger.info(
                "claude_completion",
                extra={
                    "model": self._model,
                    "elapsed_ms": int(elapsed * 1000),
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens,
                    "total_tokens": total_tokens,
                    "budget_remaining": budget_tracker.remaining_today,
                }
            )

            return content

        except anthropic.RateLimitError as e:
            raise LLMError("Rate limit de Anthropic alcanzado", "anthropic", self._model) from e
        except Exception as e:
            raise LLMError(str(e), "anthropic", self._model) from e


# ─── FACTORY ─────────────────────────────────────────────────────────────────

def get_llm_provider(provider_override: str | None = None) -> LLMProvider:
    """
    Factory que instancia el proveedor correcto según el ambiente.
    
    Orden de resolución:
    1. provider_override (para tests o routing por agente)
    2. Variable de entorno LLM_PROVIDER
    3. Default: anthropic (seguro para producción)
    
    Routing por agente (opcional — reducir costos en prod):
    Los agentes mecánicos pueden usar Groq incluso en prod.
    Configurar con GROQ_FOR_MECHANICAL_AGENTS=true.
    """
    provider = provider_override or os.getenv("LLM_PROVIDER", "anthropic")

    if provider == "groq":
        return GroqProvider()
    elif provider == "anthropic":
        return ClaudeProvider()
    else:
        raise ValueError(
            f"LLM_PROVIDER='{provider}' no reconocido. "
            f"Valores válidos: 'groq', 'anthropic'"
        )


def get_provider_for_agent(agent_name: str) -> LLMProvider:
    """
    Routing de proveedor por tipo de agente.
    
    Agentes creativos/analíticos → Claude (mejor razonamiento)
    Agentes mecánicos/estructurales → Groq (más barato, suficiente)
    
    Solo activo si GROQ_FOR_MECHANICAL_AGENTS=true en producción.
    """
    use_groq_for_mechanical = (
        os.getenv("GROQ_FOR_MECHANICAL_AGENTS", "false").lower() == "true"
        and os.getenv("ENVIRONMENT") == "production"
    )

    MECHANICAL_AGENTS = {"validador", "gaps", "artefactos", "export"}

    if use_groq_for_mechanical and agent_name.lower() in MECHANICAL_AGENTS:
        logger.debug(f"Usando Groq para agente mecánico: {agent_name}")
        return GroqProvider()

    return get_llm_provider()
