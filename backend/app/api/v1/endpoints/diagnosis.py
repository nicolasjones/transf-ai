"""
app/api/v1/endpoints/diagnosis.py — Outputs del diagnóstico
"""

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.db import UserDB, DiagnosticoDB
from app.repositories.project_repository import ProjectRepository

router = APIRouter()


@router.get("/{proyecto_id}/diagnosis")
async def get_diagnosis(
    proyecto_id: str,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    proj_repo = ProjectRepository(db)
    if not proj_repo.get_by_id(proyecto_id, current_user.id):
        raise HTTPException(status_code=404, detail={"code": "PROJECT_NOT_FOUND", "message": "Proyecto no encontrado."})

    diagnostico = db.query(DiagnosticoDB).filter(
        DiagnosticoDB.proyecto_id == proyecto_id
    ).first()

    if not diagnostico:
        raise HTTPException(status_code=404, detail={
            "code": "DIAGNOSIS_NOT_READY",
            "message": "El proyecto no tiene un diagnóstico completado aún."
        })

    def parse(field):
        if not field:
            return None
        try:
            return json.loads(field)
        except Exception:
            return None

    return {
        "proyecto_id": proyecto_id,
        "job_id": diagnostico.job_id,
        "dolores":       parse(diagnostico.dolores_json),
        "sistemas":      parse(diagnostico.sistemas_json),
        "stakeholders":  parse(diagnostico.stakeholders_json),
        "iniciativas":   parse(diagnostico.iniciativas_json),
        "gaps":          parse(diagnostico.gaps_json),
        "validacion":    parse(diagnostico.validacion_json),
        "orquestador":   parse(diagnostico.orquestador_json),
        "madurez":       parse(diagnostico.madurez_json),
        "cuestionario":  parse(diagnostico.cuestionario_json),
        "generated_at":  diagnostico.generated_at.isoformat(),
    }
