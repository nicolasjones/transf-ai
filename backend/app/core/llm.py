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


class RateLimitError(LLMError):
    """429 — límite de tokens o requests del proveedor agotado."""
    pass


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
                temperature=0.4,  # Ajustado de 0.1 para ser más proactivo en la detección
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
            # Detectar 429 rate limit de Groq
            err_str = str(e)
            if "rate_limit" in err_str.lower() or "429" in err_str or "Rate limit" in err_str:
                raise RateLimitError(err_str, "groq", self._model) from e
            raise LLMError(err_str, "groq", self._model) from e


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
            raise RateLimitError(str(e), "anthropic", self._model) from e
# ─── GEMINI PROVIDER ──────────────────────────────────────────────────────────

class GeminiProvider(LLMProvider):
    """
    Proveedor para desarrollo y producción con Google Gemini.
    Usa la API REST directa para evitar dependencias extras.
    
    Ventajas:
    - 1M tokens de contexto (Gemini 1.5 Flash)
    - Generoso tier gratuito para desarrollo
    - Muy estable en español
    """

    DEFAULT_MODEL = "gemini-flash-latest"

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self._api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self._api_key:
             raise ValueError("GOOGLE_API_KEY no está configurada")
        self._model = model or self.DEFAULT_MODEL

    @property
    def model_name(self) -> str:
        return self._model

    async def complete(self, system: str, user: str) -> str:
        import httpx
        
        # Endpoint de Google AI Studio (Usando v1beta para soporte de systemInstruction)
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self._model}:generateContent?key={self._api_key}"
        
        # Preparamos el prompt combinado para máxima compatibilidad (algunos endpoints de Google tienen problemas con systemInstruction)
        combined_prompt = f"INSTRUCCIONES DEL SISTEMA:\n{system}\n\nUSUARIO:\n{user}"
        
        # safetySettings para evitar que el filtro de seguridad de Google bloquee
        # transcripciones industriales (ej: frigoríficos, industrias con palabras sensibles)
        payload = {
            "contents": [{"parts": [{"text": combined_prompt}]}],
            "generationConfig": {
                "temperature": 0.4,
                "maxOutputTokens": 8192,
            },
            "safetySettings": [
                {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"}
            ]
        }

        start = time.time()
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(url, json=payload, timeout=180.0)
                
                if resp.status_code == 429:
                    raise RateLimitError("Gemini Quota Exceeded", "gemini", self._model)
                if resp.status_code != 200:
                    raise LLMError(f"HTTP {resp.status_code}: {resp.text}", "gemini", self._model)

                data = resp.json()
                
                # Manejar casos donde Google devuelve éxito pero lista vacía por filtros adicionales
                if not data.get("candidates"):
                    finish_reason = "Unknown"
                    if "promptFeedback" in data:
                        finish_reason = data["promptFeedback"].get("blockReason", "Safety Blocked")
                    raise LLMError(f"Gemini no devolvió candidatos (Reason: {finish_reason})", "gemini", self._model)

                content = data["candidates"][0]["content"]["parts"][0]["text"]
                
                # Registrar tokens para el budget tracker
                from app.core.security import budget_tracker
                usage = data.get("usageMetadata", {})
                total_tokens = usage.get("totalTokenCount", 0)
                if total_tokens > 0:
                    budget_tracker.register_usage(total_tokens)

                elapsed = time.time() - start
                logger.info(
                    "gemini_completion", 
                    extra={
                        "model": self._model, 
                        "elapsed_ms": int(elapsed * 1000),
                        "total_tokens": total_tokens,
                        "budget_remaining": budget_tracker.remaining_today,
                    }
                )
                
                return content

        except Exception as e:
            if isinstance(e, (RateLimitError, LLMError)):
                raise e
            raise LLMError(str(e), "gemini", self._model) from e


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
    elif provider == "gemini":
        return GeminiProvider()
    else:
        raise ValueError(
            f"LLM_PROVIDER='{provider}' no reconocido. "
            f"Valores válidos: 'groq', 'anthropic', 'gemini'"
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
