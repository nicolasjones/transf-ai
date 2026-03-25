"""
app/api/v1/router.py — Router principal que agrupa todos los endpoints.
Cada módulo de endpoints implementa las rutas del spec openapi.yaml.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    projects,
    transcriptions,
    pipeline,
    diagnosis,
    questions,
    chat,
    export,
)

api_router = APIRouter()

api_router.include_router(auth.router,           prefix="/auth",    tags=["Auth"])
api_router.include_router(projects.router,       prefix="/projects",tags=["Proyectos"])
api_router.include_router(transcriptions.router, prefix="/projects",tags=["Transcripciones"])
api_router.include_router(pipeline.router,       prefix="/projects",tags=["Pipeline"])
api_router.include_router(diagnosis.router,      prefix="/projects",tags=["Diagnóstico"])
api_router.include_router(questions.router,      prefix="/projects",tags=["Cuestionario"])
api_router.include_router(chat.router,           prefix="/projects",tags=["Chat RAG"])
api_router.include_router(export.router,         prefix="/projects",tags=["Export"])
