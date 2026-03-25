"""
app/api/v1/endpoints/chat.py — RAG chat sobre transcripciones
"""

from fastapi import APIRouter, Depends, HTTPException, Request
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
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj_repo = ProjectRepository(db)
    if not proj_repo.get_by_id(proyecto_id, current_user.id):
        raise HTTPException(status_code=404, detail={"code": "PROJECT_NOT_FOUND", "message": "Proyecto no encontrado."})

    # Buscar en el vector store
    from app.core.vector_store import get_vector_store
    vs = get_vector_store()

    fragmentos = await vs.search(
        query=body.mensaje,
        k=5,
        filter_ids=body.transcripcion_ids if body.transcripcion_ids else None,
    )

    if not fragmentos:
        return {
            "respuesta": "No encontré información relevante sobre eso en las transcripciones del proyecto.",
            "fuentes": [],
            "tokens_usados": 0,
        }

    # Generar respuesta con el LLM
    from app.core.llm import get_llm_provider
    llm = get_llm_provider()

    contexto = "\n\n---\n\n".join(fragmentos)
    system = """Sos un asistente de consultoría que responde preguntas sobre transcripciones de entrevistas empresariales.
Respondé en español, de forma concisa y citando los fragmentos relevantes.
Solo usá la información que está en el contexto — no inventes nada."""

    user = f"""Pregunta: {body.mensaje}

Contexto de las transcripciones:
{contexto}

Respondé la pregunta basándote únicamente en el contexto."""

    respuesta = await llm.complete(system, user)

    return {
        "respuesta": respuesta,
        "fuentes": [
            {"fragmento": f[:200], "relevancia": 0.8 - (i * 0.1)}
            for i, f in enumerate(fragmentos)
        ],
        "tokens_usados": len(user.split()) + len(respuesta.split()),
    }
