"""
app/core/security.py — Configuración de seguridad centralizada.

Contiene:
  - Rate limiting con slowapi
  - Budget tracker para costos de LLM
  - Headers de seguridad HTTP
  - Sanitización de inputs (prevención de prompt injection)
"""

import os
import re
import hashlib
from datetime import date
from typing import Callable
from functools import wraps

from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request, Response
from fastapi.responses import JSONResponse


# ─── RATE LIMITER ─────────────────────────────────────────────────────────────

def get_user_id_or_ip(request: Request) -> str:
    """
    Clave para el rate limiter: usa el user_id autenticado si existe,
    sino cae a la IP. Esto evita que compartir IPs (NAT corporativo)
    bloquee a usuarios legítimos.
    """
    user = getattr(request.state, "user", None)
    if user and hasattr(user, "id"):
        return f"user:{user.id}"
    return f"ip:{get_remote_address(request)}"


limiter = Limiter(
    key_func=get_user_id_or_ip,
    default_limits=["200/minute"],  # Límite global fallback
    headers_enabled=True,           # Incluye X-RateLimit-* en todas las responses
)


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> Response:
    """Handler customizado para 429 — devuelve JSON consistente con el spec."""
    retry_after = getattr(exc, "retry_after", 60)
    return JSONResponse(
        status_code=429,
        content={
            "code": "RATE_LIMIT_EXCEEDED",
            "message": f"Límite de requests alcanzado. Reintentá en {retry_after} segundos.",
        },
        headers={
            "Retry-After": str(retry_after),
        }
    )


# Límites específicos por endpoint (usados como decoradores)
RATE_LIMITS = {
    "run_pipeline":         "5/hour",
    "ingest_transcripcion": "10/hour",
    "generate_questions":   "10/hour",
    "chat_rag":             "30/hour",
    "export":               "20/hour",
    "auth_login":           "10/minute",
    "auth_google":          "10/minute",
    "create_project":       "20/hour",
}


# ─── BUDGET TRACKER ───────────────────────────────────────────────────────────

class BudgetTracker:
    """
    Controla el consumo diario de tokens LLM para prevenir costos descontrolados.
    
    Si el consumo diario supera MAX_TOKENS_PER_DAY, bloquea nuevas ejecuciones
    hasta el día siguiente. Se resetea automáticamente a medianoche.
    
    Con MAX_TOKENS_PER_DAY=500000 y Claude Sonnet:
    - Input: ~500k tokens × $3/1M = $1.50/día máximo
    - Equivale a ~1000 proyectos completos por día — muy por encima del uso normal
    """

    def __init__(self):
        self._max_per_day = int(os.getenv("MAX_TOKENS_PER_DAY", "500000"))
        self._consumed_today = 0
        self._date = date.today()

    def _reset_if_new_day(self) -> None:
        today = date.today()
        if today > self._date:
            self._consumed_today = 0
            self._date = today

    def can_run(self, estimated_tokens: int) -> bool:
        """Verifica si hay presupuesto disponible para una ejecución estimada."""
        self._reset_if_new_day()
        return (self._consumed_today + estimated_tokens) <= self._max_per_day

    def register_usage(self, tokens: int) -> None:
        """Registra el consumo real después de una ejecución."""
        self._reset_if_new_day()
        self._consumed_today += tokens

    @property
    def remaining_today(self) -> int:
        self._reset_if_new_day()
        return max(0, self._max_per_day - self._consumed_today)

    @property
    def consumed_today(self) -> int:
        self._reset_if_new_day()
        return self._consumed_today


# Instancia global del budget tracker
budget_tracker = BudgetTracker()


# ─── SANITIZACIÓN DE INPUTS ───────────────────────────────────────────────────

# Patrones de prompt injection a detectar y neutralizar
_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"ignorá?\s+(todo\s+lo\s+anterior|las\s+instrucciones)",
    r"new\s+instructions?:",
    r"nuevas?\s+instrucciones?:",
    r"system\s*:",
    r"<\s*system\s*>",
    r"\[INST\]",
    r"###\s*instruction",
    r"you\s+are\s+now",
    r"ahora\s+sos",
    r"act\s+as\s+",
    r"actuá?\s+como\s+",
    r"jailbreak",
    r"DAN\s+mode",
]

_INJECTION_REGEX = re.compile(
    "|".join(_INJECTION_PATTERNS),
    re.IGNORECASE | re.MULTILINE
)


def sanitize_transcripcion(text: str) -> str:
    """
    Sanitiza el texto de una transcripción antes de pasarlo a los prompts.
    
    NO elimina el texto sospechoso — lo marca con [CONTENIDO_FILTRADO] para
    que el auditor pueda ver qué fue interceptado. Esto es importante para
    la trazabilidad y para debugging.
    
    El texto sanitizado va en el user prompt, nunca en el system prompt.
    """
    if not text:
        return text

    sanitized = _INJECTION_REGEX.sub("[CONTENIDO_FILTRADO]", text)

    if sanitized != text:
        # Log del intento de injection (sin loggear el texto completo)
        text_hash = hashlib.sha256(text.encode()).hexdigest()[:16]
        print(f"[SECURITY] Posible prompt injection detectado. Hash: {text_hash}")

    return sanitized


def sanitize_user_input(text: str, max_length: int = 10000) -> str:
    """
    Sanitización general para cualquier input del usuario.
    Trunca si excede max_length y aplica sanitización de injection.
    """
    if not text:
        return text

    # Truncar si es muy largo
    if len(text) > max_length:
        text = text[:max_length] + "\n[TRUNCADO POR LÍMITE DE LONGITUD]"

    return sanitize_transcripcion(text)


def is_safe_filename(filename: str) -> bool:
    """Verifica que un nombre de archivo no tenga path traversal."""
    return bool(re.match(r'^[a-zA-Z0-9._\-\s]+$', filename))


# ─── HEADERS DE SEGURIDAD HTTP ────────────────────────────────────────────────

SECURITY_HEADERS = {
    "X-Frame-Options": "SAMEORIGIN",
    "X-Content-Type-Options": "nosniff",
    "X-XSS-Protection": "1; mode=block",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    # HSTS — solo en producción (Nginx lo agrega, pero también desde FastAPI)
    # "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
}


async def add_security_headers(request: Request, call_next: Callable) -> Response:
    """Middleware que agrega headers de seguridad a todas las respuestas."""
    if request.scope.get("type") == "websocket":
        return await call_next(request)

    response = await call_next(request)
    for header, value in SECURITY_HEADERS.items():
        response.headers[header] = value
    return response


# ─── ENCRIPTACIÓN DE DATOS SENSIBLES ─────────────────────────────────────────

def get_encryption_key() -> bytes:
    """
    Obtiene la clave de encriptación desde variables de entorno.
    La clave nunca vive en la DB ni en el código.
    """
    key = os.getenv("ENCRYPTION_KEY")
    if not key:
        if os.getenv("ENVIRONMENT") == "production":
            raise ValueError(
                "ENCRYPTION_KEY es requerida en producción. "
                "Generá una con: python -c \"from cryptography.fernet import Fernet; "
                "print(Fernet.generate_key().decode())\""
            )
        # En desarrollo, usar una clave fija (nunca datos reales en dev)
        key = "dev-key-not-secure-never-use-in-production-32b"

    return key.encode()[:32].ljust(32, b'0')


def encrypt_sensitive(text: str) -> str:
    """Encripta texto sensible (transcripciones) antes de guardar en DB."""
    try:
        from cryptography.fernet import Fernet
        import base64

        key = base64.urlsafe_b64encode(get_encryption_key())
        f = Fernet(key)
        return f.encrypt(text.encode()).decode()
    except ImportError:
        # cryptography no instalado — en dev es aceptable, en prod falla antes
        if os.getenv("ENVIRONMENT") == "production":
            raise
        return text  # Dev: sin encriptación


def decrypt_sensitive(encrypted: str) -> str:
    """Desencripta texto sensible al leer de la DB."""
    try:
        from cryptography.fernet import Fernet
        import base64

        key = base64.urlsafe_b64encode(get_encryption_key())
        f = Fernet(key)
        return f.decrypt(encrypted.encode()).decode()
    except ImportError:
        if os.getenv("ENVIRONMENT") == "production":
            raise
        return encrypted
    except Exception:
        # Si falla el decrypt (texto no encriptado en dev), devolver tal cual
        return encrypted
