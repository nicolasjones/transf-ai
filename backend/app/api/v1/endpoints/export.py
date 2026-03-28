"""
app/api/v1/endpoints/export.py — Generación de artefactos
"""

import os
import uuid
import tempfile
from pathlib import Path
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.security import limiter, RATE_LIMITS
from app.core.database import get_db
from app.models.db import UserDB, DiagnosticoDB
from app.repositories.project_repository import ProjectRepository

router = APIRouter()

MIME_TYPES = {
    "pdf": "application/pdf",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


class ExportRequest(BaseModel):
    artefacto: str
    formato: str
    destinatario: str = "directorio"


@router.post("/{proyecto_id}/export")
@limiter.limit(RATE_LIMITS["export"])
async def export_artifact(
    proyecto_id: str,
    body: ExportRequest,
    request: Request,
    response: Response,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.formato not in MIME_TYPES:
        raise HTTPException(status_code=422, detail={
            "code": "INVALID_FORMAT",
            "message": f"Formato '{body.formato}' no soportado. Usar: pdf, pptx, docx"
        })

    proyecto = ProjectRepository(db).get_by_id(proyecto_id, current_user.id)
    if not proyecto:
        raise HTTPException(status_code=404, detail={"code": "PROJECT_NOT_FOUND", "message": "No encontrado."})

    diagnostico = db.query(DiagnosticoDB).filter(
        DiagnosticoDB.proyecto_id == proyecto_id
    ).first()

    if not diagnostico:
        raise HTTPException(status_code=422, detail={
            "code": "DIAGNOSIS_INCOMPLETE",
            "message": "El proyecto no tiene diagnóstico completado. Corré el pipeline primero."
        })

    # Generar el archivo
    from app.services.export_service import ExportService

    data = {
        "dolores_json":      diagnostico.dolores_json,
        "sistemas_json":     diagnostico.sistemas_json,
        "stakeholders_json": diagnostico.stakeholders_json,
        "iniciativas_json":  diagnostico.iniciativas_json,
        "gaps_json":         diagnostico.gaps_json,
        "orquestador_json":  diagnostico.orquestador_json,
        "madurez_json":      diagnostico.madurez_json,
    }

    service = ExportService(data, proyecto.nombre_cliente)

    try:
        if body.formato == "pdf":
            file_bytes = service.export_pdf(body.artefacto, body.destinatario)
        elif body.formato == "pptx":
            file_bytes = service.export_pptx(body.artefacto, body.destinatario)
        elif body.formato == "docx":
            file_bytes = service.export_docx(body.artefacto, body.destinatario)
    except Exception as e:
        raise HTTPException(status_code=500, detail={
            "code": "EXPORT_FAILED",
            "message": f"Error generando el archivo: {str(e)}"
        })

    # Nombre del archivo
    nombre_cliente = proyecto.nombre_cliente.lower().replace(" ", "_")
    fecha = datetime.now().strftime("%Y%m%d")
    filename = f"{nombre_cliente}_{body.artefacto}_{fecha}.{body.formato}"

    return Response(
        content=file_bytes,
        media_type=MIME_TYPES[body.formato],
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(file_bytes)),
        }
    )
