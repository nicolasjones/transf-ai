"""
app/api/v1/endpoints/chat.py — RAG chat sobre transcripciones
"""

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.security import limiter, RATE_LIMITS
from app.core.database import get_db
from app.models.db import UserDB
from app.repositories.project_repository import ProjectRepository

router = APIRouter()


class ChatRequest(BaseModel):
    mensaje: str = Field(min_length=3, max_length=1000)
    transcripcion_ids: list[str] = []


@router.post("/{proyecto_id}/chat")
@limiter.limit(RATE_LIMITS["chat_rag"])
async def chat(
    proyecto_id: str,
    body: ChatRequest,
    request: Request,
    response: Response,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj_repo = ProjectRepository(db)
    proyecto = proj_repo.get_by_id(proyecto_id, current_user.id)
    if not proyecto:
        raise HTTPException(status_code=404, detail={"code": "PROJECT_NOT_FOUND", "message": "Proyecto no encontrado."})

    # 2. Buscar el diagnóstico si existe (para darle contexto estructurado)
    from app.models.db import DiagnosticoDB
    diagnostico = db.query(DiagnosticoDB).filter(DiagnosticoDB.proyecto_id == proyecto_id).first()

    # 3. Buscar en el vector store (RAG sobre transcripciones)
    from app.core.vector_store import get_vector_store
    try:
        vs = get_vector_store()
        fragmentos = await vs.search(
            query=body.mensaje,
            k=5,
            filter_ids=body.transcripcion_ids if body.transcripcion_ids else None,
        )
    except Exception as e:
        # Vector store no disponible o colección vacía — continuar sin fragmentos
        fragmentos = []

    # 4. Generar respuesta con el LLM
    from app.core.llm import get_llm_provider, LLMError
    try:
        llm = get_llm_provider()
    except ValueError as e:
        raise HTTPException(
            status_code=503,
            detail={"code": "LLM_NOT_CONFIGURED", "message": "El proveedor LLM no está configurado. Verificá LLM_PROVIDER y la API key correspondiente."},
        )

    transcripciones_context = "\n\n---\n\n".join(fragmentos) if fragmentos else "No se encontraron fragmentos relevantes."

    # Preparar contexto del diagnóstico (manejar campos None)
    diag_context = "Aún no se ha realizado un diagnóstico completo."
    if diagnostico:
        dolores = (diagnostico.dolores_json or "")[:1000]
        sistemas = (diagnostico.sistemas_json or "")[:1000]
        iniciativas = (diagnostico.iniciativas_json or "")[:1000]
        diag_context = f"""
Dolores detectados: {dolores}...
Sistemas identificados: {sistemas}...
Iniciativas propuestas: {iniciativas}...
        """

    system = f"""Sos un asistente senior de consultoría de Agenmatica.
Tu objetivo es ayudar al consultor a analizar el caso del cliente: {proyecto.nombre_cliente} (Industria: {proyecto.industria}).

Tenés acceso a dos fuentes de información:
1. Fragmentos de las transcripciones de las entrevistas (RAG).
2. El diagnóstico preliminar generado por los agentes especializados.

Respondé en español, de forma profesional y concisa. Si la información no está en el contexto, indicalo claramente.
Cita nombres de sistemas o personas cuando aparezcan en las transcripciones."""

    user = f"""Pregunta del consultor: {body.mensaje}

--- CONTEXTO DEL DIAGNÓSTICO ACTUAL ---
{diag_context}

--- FRAGMENTOS RELEVANTES DE TRANSCRIPCIONES ---
{transcripciones_context}

Respondé basándote en la información anterior."""

    try:
        respuesta = await llm.complete(system, user)
    except LLMError as e:
        raise HTTPException(
            status_code=502,
            detail={"code": "LLM_ERROR", "message": str(e)},
        )

    return {
        "respuesta": respuesta,
        "fuentes": [
            {"fragmento": f[:200], "relevancia": 0.8 - (i * 0.1)}
            for i, f in enumerate(fragmentos)
        ],
        "tokens_usados": len(user.split()) + len(respuesta.split()),
    }
