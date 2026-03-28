"""
app/api/v1/endpoints/projects.py
"""
from fastapi import APIRouter, Depends, HTTPException, Request, Query, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.auth import get_current_user
from app.core.database import get_db
from app.core.security import limiter, RATE_LIMITS
from app.models.db import UserDB, ProyectoDB, ProyectoEstadoDB
import uuid

router = APIRouter()


class CreateProyectoRequest(BaseModel):
    nombre_cliente: str
    industria: str
    tamano: str | None = None
    objetivo: str
    restricciones: list[str] = []
    prioridades: list[str] = []
    areas_pendientes: list[str] = []


@router.get("")
async def list_projects(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    estado: str | None = None,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(ProyectoDB).filter(
        ProyectoDB.user_id == current_user.id,
        ProyectoDB.estado != ProyectoEstadoDB.archivado,
    )
    if estado:
        query = query.filter(ProyectoDB.estado == estado)

    total = query.count()
    items = query.order_by(ProyectoDB.updated_at.desc()) \
                 .offset((page - 1) * page_size).limit(page_size).all()

    return {"items": [_serialize_proyecto(p) for p in items],
            "total": total, "page": page, "page_size": page_size}


@router.post("", status_code=201)
@limiter.limit(RATE_LIMITS["create_project"])
async def create_project(
    request: Request,
    response: Response,
    body: CreateProyectoRequest,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = ProyectoDB(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        nombre_cliente=body.nombre_cliente,
        industria=body.industria,
        tamano=body.tamano,
        objetivo=body.objetivo,
        estado=ProyectoEstadoDB.borrador,
    )
    p.restricciones = body.restricciones
    p.prioridades = body.prioridades
    p.areas_pendientes = body.areas_pendientes
    db.add(p)
    db.commit()
    db.refresh(p)
    return _serialize_proyecto(p)


@router.get("/{proyecto_id}")
async def get_project(
    proyecto_id: str,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = _get_or_404(db, proyecto_id, current_user.id)
    return _serialize_proyecto(p)


@router.patch("/{proyecto_id}")
async def update_project(
    proyecto_id: str,
    body: CreateProyectoRequest,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = _get_or_404(db, proyecto_id, current_user.id)
    for field, value in body.model_dump(exclude_none=True).items():
        if hasattr(p, field):
            setattr(p, field, value)
    p.restricciones = body.restricciones
    p.prioridades = body.prioridades
    p.areas_pendientes = body.areas_pendientes
    db.commit()
    db.refresh(p)
    return _serialize_proyecto(p)


@router.delete("/{proyecto_id}", status_code=204)
async def archive_project(
    proyecto_id: str,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = _get_or_404(db, proyecto_id, current_user.id)
    p.estado = ProyectoEstadoDB.archivado
    db.commit()


def _get_or_404(db, proyecto_id: str, user_id: str) -> ProyectoDB:
    p = db.query(ProyectoDB).filter(
        ProyectoDB.id == proyecto_id, ProyectoDB.user_id == user_id
    ).first()
    if not p:
        raise HTTPException(status_code=404, detail={
            "code": "PROJECT_NOT_FOUND", "message": "Proyecto no encontrado."})
    return p


def _serialize_proyecto(p: ProyectoDB) -> dict:
    return {
        "id": p.id, "nombre_cliente": p.nombre_cliente, "industria": p.industria,
        "tamano": p.tamano, "objetivo": p.objetivo, "estado": p.estado.value,
        "restricciones": p.restricciones, "prioridades": p.prioridades,
        "areas_entrevistadas": p.areas_entrevistadas, "areas_pendientes": p.areas_pendientes,
        "transcripciones_count": len(p.transcripciones) if p.transcripciones else 0,
        "ultimo_pipeline_at": p.ultimo_pipeline_at.isoformat() if p.ultimo_pipeline_at else None,
        "created_at": p.created_at.isoformat(), "updated_at": p.updated_at.isoformat(),
    }
