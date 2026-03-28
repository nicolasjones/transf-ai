"""
app/api/v1/endpoints/questions.py — Cuestionario del proyecto
"""

import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional

from app.core.auth import get_current_user
from app.core.security import limiter, RATE_LIMITS
from app.core.database import get_db
from app.models.db import UserDB, PreguntaDB
from app.repositories.project_repository import ProjectRepository

router = APIRouter()


class CreatePreguntaRequest(BaseModel):
    texto: str = Field(min_length=10)
    area: Optional[str] = None
    cuadrante: Optional[str] = None
    prioridad: str = "Media"


def q_to_dict(q: PreguntaDB) -> dict:
    return {
        "id": q.id, "texto": q.texto, "area": q.area,
        "cuadrante": q.cuadrante, "fuente": q.fuente,
        "prioridad": q.prioridad, "respondida": q.respondida,
        "respuesta_extraida": q.respuesta_extraida,
        "cita_textual": q.cita_textual,
        "confianza_respuesta": q.confianza_respuesta,
    }


@router.get("/{proyecto_id}/questions")
async def list_questions(
    proyecto_id: str,
    fuente: Optional[str] = None,
    respondida: Optional[bool] = None,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not ProjectRepository(db).get_by_id(proyecto_id, current_user.id):
        raise HTTPException(status_code=404, detail={"code": "PROJECT_NOT_FOUND", "message": "No encontrado."})

    query = db.query(PreguntaDB).filter(PreguntaDB.proyecto_id == proyecto_id)
    if fuente:
        query = query.filter(PreguntaDB.fuente == fuente)
    if respondida is not None:
        query = query.filter(PreguntaDB.respondida == respondida)

    return [q_to_dict(q) for q in query.order_by(PreguntaDB.orden).all()]


@router.post("/{proyecto_id}/questions", status_code=201)
async def add_question(
    proyecto_id: str,
    body: CreatePreguntaRequest,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not ProjectRepository(db).get_by_id(proyecto_id, current_user.id):
        raise HTTPException(status_code=404, detail={"code": "PROJECT_NOT_FOUND", "message": "No encontrado."})

    q = PreguntaDB(
        id=str(uuid.uuid4()),
        proyecto_id=proyecto_id,
        texto=body.texto,
        area=body.area,
        cuadrante=body.cuadrante,
        prioridad=body.prioridad,
        fuente="usuario",
    )
    db.add(q)
    db.commit()
    db.refresh(q)
    return q_to_dict(q)


@router.post("/{proyecto_id}/questions/generate")
@limiter.limit(RATE_LIMITS["generate_questions"])
async def generate_questions(
    proyecto_id: str,
    request: Request,
    response: Response,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proyecto = ProjectRepository(db).get_by_id(proyecto_id, current_user.id)
    if not proyecto:
        raise HTTPException(status_code=404, detail={"code": "PROJECT_NOT_FOUND", "message": "No encontrado."})

    # Sugerencias de la IA basadas en contexto del proyecto
    from app.core.llm import get_llm_provider
    import json as _json

    llm = get_llm_provider()
    system = """Sos un consultor de transformación digital. Generá preguntas de diagnóstico para entrevistar a stakeholders de una empresa.
Devolvé ÚNICAMENTE JSON válido."""

    user = f"""Empresa: {proyecto.nombre_cliente}
Industria: {proyecto.industria}
Objetivo: {proyecto.objetivo}

Generá 10 preguntas de diagnóstico organizadas en este JSON:
{{"sugeridas_ia": [{{"texto": "pregunta", "area": "área", "cuadrante": "Tecnología", "prioridad": "Alta"}}]}}"""

    raw = await llm.complete(system, user)

    try:
        result = _json.loads(raw)
    except Exception:
        result = {"sugeridas_ia": []}

    # Gaps de industria desde la biblioteca
    from app.utils.gaps_industria import get_gaps_para_industria, resolver_industria
    industria_key = resolver_industria(proyecto.industria) or proyecto.industria
    gaps = get_gaps_para_industria(industria_key)
    gaps_preguntas = [
        {"texto": p, "area": g.get("areas_a_entrevistar", ["General"])[0],
         "cuadrante": g.get("cuadrante", "Proceso"), "prioridad": g.get("urgencia", "Media")}
        for g in gaps[:5]
        for p in g.get("preguntas", [])[:2]
    ]

    return {
        "sugeridas_ia": result.get("sugeridas_ia", []),
        "gaps_industria": gaps_preguntas,
    }


@router.delete("/{proyecto_id}/questions/{question_id}", status_code=204)
async def delete_question(
    proyecto_id: str,
    question_id: str,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(PreguntaDB).filter(
        PreguntaDB.id == question_id,
        PreguntaDB.proyecto_id == proyecto_id,
    ).first()
    if not q:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Pregunta no encontrada."})
    db.delete(q)
    db.commit()
    return None
