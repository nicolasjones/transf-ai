"""
app/api/v1/endpoints/transcriptions.py
"""

from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional
from datetime import date

from app.core.auth import get_current_user
from app.core.security import limiter, RATE_LIMITS
from app.core.database import get_db
from app.models.db import UserDB
from app.repositories.project_repository import ProjectRepository
from app.repositories.transcription_repository import TranscriptionRepository

router = APIRouter()


class IngestRequest(BaseModel):
    contenido: str = Field(min_length=100)
    area: Optional[str] = None
    fecha_reunion: Optional[str] = None
    participantes: list[str] = []


def t_to_dict(t) -> dict:
    return {
        "id": t.id,
        "proyecto_id": t.proyecto_id,
        "area": t.area,
        "fecha_reunion": t.fecha_reunion,
        "participantes": t.participantes,
        "word_count": t.word_count,
        "embeddings_indexados": t.embeddings_indexados,
        "created_at": t.created_at.isoformat(),
    }


@router.get("/{proyecto_id}/transcriptions")
async def list_transcriptions(
    proyecto_id: str,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj_repo = ProjectRepository(db)
    if not proj_repo.get_by_id(proyecto_id, current_user.id):
        raise HTTPException(status_code=404, detail={"code": "PROJECT_NOT_FOUND", "message": "Proyecto no encontrado."})

    repo = TranscriptionRepository(db)
    return [t_to_dict(t) for t in repo.list_by_project(proyecto_id)]


@router.post("/{proyecto_id}/transcriptions", status_code=201)
@limiter.limit(RATE_LIMITS["ingest_transcripcion"])
async def ingest_transcription(
    proyecto_id: str,
    body: IngestRequest,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj_repo = ProjectRepository(db)
    proyecto = proj_repo.get_by_id(proyecto_id, current_user.id)
    if not proyecto:
        raise HTTPException(status_code=404, detail={"code": "PROJECT_NOT_FOUND", "message": "Proyecto no encontrado."})

    repo = TranscriptionRepository(db)
    t = repo.create(
        proyecto_id=proyecto_id,
        contenido=body.contenido,
        area=body.area,
        fecha_reunion=body.fecha_reunion,
        participantes=body.participantes,
    )

    # Actualizar áreas entrevistadas en el proyecto
    if body.area and body.area not in proyecto.areas_entrevistadas:
        areas = proyecto.areas_entrevistadas
        areas.append(body.area)
        proyecto.areas_entrevistadas = areas
        db.commit()

    # Indexar embeddings en background
    background_tasks.add_task(_index_embeddings, t.id, body.contenido, proyecto_id)

    return t_to_dict(t)


async def _index_embeddings(transcripcion_id: str, contenido: str, proyecto_id: str):
    """Indexa los embeddings en background después de guardar la transcripción."""
    try:
        from app.core.vector_store import get_vector_store
        from app.core.database import SessionLocal
        from app.repositories.transcription_repository import TranscriptionRepository

        vs = get_vector_store()
        await vs.index(
            doc_id=transcripcion_id,
            text=contenido,
            metadata={"proyecto_id": proyecto_id}
        )

        db = SessionLocal()
        try:
            repo = TranscriptionRepository(db)
            repo.mark_indexed(transcripcion_id)
        finally:
            db.close()
    except Exception as e:
        import structlog
        structlog.get_logger().error("embedding_index_failed", error=str(e), id=transcripcion_id)
