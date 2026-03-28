"""
app/api/v1/endpoints/pipeline.py

POST /projects/{proyecto_id}/run — inicia el pipeline de diagnóstico.

Diseño async:
  1. El endpoint encola el job en Celery y devuelve job_id inmediatamente (202)
  2. Celery worker corre el pipeline de 11 agentes en background
  3. El progreso se publica en Redis
  4. El frontend se suscribe al WebSocket /ws/jobs/{job_id} para ver el progreso

Rate limit: 5 ejecuciones por hora por proyecto (ADR-003)
Budget check: verifica que haya tokens disponibles antes de encolar
"""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, BackgroundTasks
from pydantic import BaseModel, Field

from app.core.auth import get_current_user
from app.core.security import limiter, budget_tracker, RATE_LIMITS
from app.models.db import UserDB, ProyectoDB, JobDB, JobEstadoDB
from app.core.database import get_db
from app.workers.pipeline_worker import execute_pipeline
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import uuid

router = APIRouter()

TOKENS_ESTIMADOS_POR_RUN = 50_000  # Estimación conservadora para el budget check


class RunPipelineRequest(BaseModel):
    transcripcion_ids: list[str] = Field(default=[])
    agentes: list[str] = Field(default=[])


class JobResponse(BaseModel):
    job_id: str
    proyecto_id: str
    estado: str
    fase_actual: str | None = None
    progreso: int = 0
    agentes_completados: list[str] = []
    error_message: str | None = None
    created_at: datetime
    completed_at: datetime | None = None
    tokens_consumidos: int | None = None


@router.post(
    "/{proyecto_id}/run",
    response_model=JobResponse,
    status_code=202,
    summary="Iniciar el pipeline de diagnóstico",
    responses={
        202: {"description": "Pipeline encolado"},
        404: {"description": "Proyecto no encontrado"},
        409: {"description": "Pipeline ya corriendo"},
        429: {"description": "Rate limit o budget alcanzado"},
    }
)
@limiter.limit(RATE_LIMITS["run_pipeline"])
async def run_pipeline(
    proyecto_id: str,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    body: RunPipelineRequest = RunPipelineRequest(),
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # ── 1. Verificar que el proyecto existe y pertenece al usuario ──────────
    proyecto = (
        db.query(ProyectoDB)
        .filter(
            ProyectoDB.id == proyecto_id,
            ProyectoDB.user_id == current_user.id,
        )
        .first()
    )
    if not proyecto:
        raise HTTPException(status_code=404, detail={
            "code": "PROJECT_NOT_FOUND",
            "message": "El proyecto no existe o no tenés acceso.",
        })

    # ── 2. Verificar que no hay un pipeline ya corriendo ───────────────────
    running_job = (
        db.query(JobDB)
        .filter(
            JobDB.proyecto_id == proyecto_id,
            JobDB.estado == JobEstadoDB.corriendo,
        )
        .first()
    )
    if running_job:
        raise HTTPException(status_code=409, detail={
            "code": "PIPELINE_ALREADY_RUNNING",
            "message": "Ya hay un pipeline en ejecución para este proyecto.",
        })

    # ── 3. Verificar budget diario de tokens ─────────────────────────────
    if not budget_tracker.can_run(TOKENS_ESTIMADOS_POR_RUN):
        raise HTTPException(status_code=429, detail={
            "code": "DAILY_BUDGET_EXCEEDED",
            "message": (
                f"Se alcanzó el límite diario de procesamiento. "
                f"Tokens disponibles hoy: {budget_tracker.remaining_today}. "
                f"El límite se resetea a medianoche UTC."
            ),
        })

    # ── 4. Crear el job en la DB ──────────────────────────────────────────
    job = JobDB(
        id=str(uuid.uuid4()),
        proyecto_id=proyecto_id,
        estado=JobEstadoDB.encolado,
        progreso=0,
    )
    db.add(job)

    # Actualizar estado del proyecto
    proyecto.estado = "pipeline_corriendo"
    proyecto.ultimo_pipeline_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(job)

    # ── 5. Encolar en BackgroundTasks (En vez de Celery para simplificar el dev local)
    background_tasks.add_task(
        execute_pipeline,
        job_id=job.id,
        proyecto_id=proyecto_id,
        user_id=current_user.id,
        transcripcion_ids=body.transcripcion_ids,
        agentes=body.agentes,
    )

    db.commit()

    return JobResponse(
        job_id=job.id,
        proyecto_id=proyecto_id,
        estado=job.estado.value,
        progreso=0,
        agentes_completados=[],
        created_at=job.created_at,
    )


@router.get(
    "/jobs/{job_id}",
    response_model=JobResponse,
    summary="Estado de un job",
)
async def get_job_status(
    job_id: str,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Polling del estado de un job. El frontend llama esto cada 3s como fallback al WS."""
    job = db.query(JobDB).filter(JobDB.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail={
            "code": "JOB_NOT_FOUND",
            "message": "Job no encontrado.",
        })

    # Verificar que el job pertenece a un proyecto del usuario
    proyecto = (
        db.query(ProyectoDB)
        .filter(
            ProyectoDB.id == job.proyecto_id,
            ProyectoDB.user_id == current_user.id,
        )
        .first()
    )
    if not proyecto:
        raise HTTPException(status_code=403, detail={
            "code": "FORBIDDEN",
            "message": "No tenés acceso a este job.",
        })

    return JobResponse(
        job_id=job.id,
        proyecto_id=job.proyecto_id,
        estado=job.estado.value,
        fase_actual=job.fase_actual,
        progreso=job.progreso,
        agentes_completados=job.agentes_completados,
        error_message=job.error_message,
        created_at=job.created_at,
        completed_at=job.completed_at,
        tokens_consumidos=job.tokens_consumidos,
    )
