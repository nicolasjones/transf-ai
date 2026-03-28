"""
app/models/db.py — Modelos SQLAlchemy.

Reglas de portabilidad SQLite ↔ PostgreSQL:
  - No usar JSONB, UUID nativo, ni ARRAY de PostgreSQL
  - JSON se guarda como String (json.dumps/loads en el repository)
  - UUIDs como String (python genera el uuid, la DB lo guarda como texto)
  - Timestamps como DateTime sin timezone (SQLite no soporta timezone)
"""

import uuid
import json
from datetime import datetime, timezone
from enum import Enum as PyEnum

from sqlalchemy import (
    Column, String, Text, Integer, Boolean,
    DateTime, ForeignKey, Index, Enum
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


def gen_uuid() -> str:
    return str(uuid.uuid4())


def now() -> datetime:
    return datetime.now(timezone.utc)


# ─── Enums ────────────────────────────────────────────────────────────────────

class ProyectoEstadoDB(str, PyEnum):
    borrador         = "borrador"
    en_diagnostico   = "en_diagnostico"
    pipeline_corriendo = "pipeline_corriendo"
    completado       = "completado"
    archivado        = "archivado"


class JobEstadoDB(str, PyEnum):
    encolado   = "encolado"
    corriendo  = "corriendo"
    completado = "completado"
    fallido    = "fallido"
    cancelado  = "cancelado"


# ─── Users ────────────────────────────────────────────────────────────────────

class UserDB(Base):
    __tablename__ = "users"

    id         = Column(String(36), primary_key=True, default=gen_uuid)
    email      = Column(String(255), unique=True, nullable=False, index=True)
    name       = Column(String(255), nullable=False)
    avatar_url = Column(String(500), nullable=True)

    # Contraseña hasheada — null si usa solo Google OAuth
    hashed_password = Column(String(255), nullable=True)

    # Google OAuth
    google_id  = Column(String(255), nullable=True, unique=True, index=True)

    is_active  = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=now, nullable=False)
    updated_at = Column(DateTime, default=now, onupdate=now, nullable=False)

    # Relaciones
    proyectos       = relationship("ProyectoDB", back_populates="user")
    audit_logs      = relationship("AuditLogDB", back_populates="user")


# ─── Proyectos ────────────────────────────────────────────────────────────────

class ProyectoDB(Base):
    __tablename__ = "proyectos"

    id              = Column(String(36), primary_key=True, default=gen_uuid)
    user_id         = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    nombre_cliente  = Column(String(200), nullable=False)
    industria       = Column(String(100), nullable=False)
    tamano          = Column(String(200), nullable=True)
    objetivo        = Column(Text, nullable=False)

    # Arrays guardados como JSON string (portabilidad SQLite ↔ PostgreSQL)
    _restricciones        = Column("restricciones",      Text, default="[]")
    _prioridades          = Column("prioridades",        Text, default="[]")
    _areas_entrevistadas  = Column("areas_entrevistadas",Text, default="[]")
    _areas_pendientes     = Column("areas_pendientes",   Text, default="[]")

    estado = Column(
        Enum(ProyectoEstadoDB),
        default=ProyectoEstadoDB.borrador,
        nullable=False
    )

    ultimo_pipeline_at = Column(DateTime, nullable=True)
    created_at         = Column(DateTime, default=now, nullable=False)
    updated_at         = Column(DateTime, default=now, onupdate=now, nullable=False)

    # Relaciones
    user            = relationship("UserDB", back_populates="proyectos")
    transcripciones = relationship("TranscripcionDB", back_populates="proyecto",
                                   cascade="all, delete-orphan")
    jobs            = relationship("JobDB", back_populates="proyecto",
                                   cascade="all, delete-orphan")
    diagnostico     = relationship("DiagnosticoDB", back_populates="proyecto",
                                   uselist=False, cascade="all, delete-orphan")
    preguntas       = relationship("PreguntaDB", back_populates="proyecto",
                                   cascade="all, delete-orphan")

    # Propiedades que serializan/deserializan los arrays JSON
    @property
    def restricciones(self) -> list:
        return json.loads(self._restricciones or "[]")

    @restricciones.setter
    def restricciones(self, value: list):
        self._restricciones = json.dumps(value, ensure_ascii=False)

    @property
    def prioridades(self) -> list:
        return json.loads(self._prioridades or "[]")

    @prioridades.setter
    def prioridades(self, value: list):
        self._prioridades = json.dumps(value, ensure_ascii=False)

    @property
    def areas_entrevistadas(self) -> list:
        return json.loads(self._areas_entrevistadas or "[]")

    @areas_entrevistadas.setter
    def areas_entrevistadas(self, value: list):
        self._areas_entrevistadas = json.dumps(value, ensure_ascii=False)

    @property
    def areas_pendientes(self) -> list:
        return json.loads(self._areas_pendientes or "[]")

    @areas_pendientes.setter
    def areas_pendientes(self, value: list):
        self._areas_pendientes = json.dumps(value, ensure_ascii=False)

    @property
    def transcripciones_count(self) -> int:
        return len(self.transcripciones)


# ─── Transcripciones ──────────────────────────────────────────────────────────

class TranscripcionDB(Base):
    __tablename__ = "transcripciones"

    id          = Column(String(36), primary_key=True, default=gen_uuid)
    proyecto_id = Column(String(36), ForeignKey("proyectos.id"), nullable=False, index=True)
    area        = Column(String(200), nullable=True)
    fecha_reunion = Column(String(10), nullable=True)  # YYYY-MM-DD como string

    _participantes = Column("participantes", Text, default="[]")

    # Contenido encriptado (ver app/core/security.py)
    contenido_encriptado = Column(Text, nullable=False)

    word_count            = Column(Integer, default=0)
    embeddings_indexados  = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime, default=now, nullable=False)

    proyecto = relationship("ProyectoDB", back_populates="transcripciones")

    @property
    def participantes(self) -> list:
        return json.loads(self._participantes or "[]")

    @participantes.setter
    def participantes(self, value: list):
        self._participantes = json.dumps(value, ensure_ascii=False)


# ─── Jobs (pipeline async) ────────────────────────────────────────────────────

class JobDB(Base):
    __tablename__ = "jobs"

    id          = Column(String(36), primary_key=True, default=gen_uuid)
    proyecto_id = Column(String(36), ForeignKey("proyectos.id"), nullable=False, index=True)
    celery_task_id = Column(String(255), nullable=True, unique=True)

    estado = Column(
        Enum(JobEstadoDB),
        default=JobEstadoDB.encolado,
        nullable=False
    )

    fase_actual            = Column(String(200), nullable=True)
    progreso               = Column(Integer, default=0)
    _agentes_completados   = Column("agentes_completados", Text, default="[]")
    error_message          = Column(Text, nullable=True)
    tokens_consumidos      = Column(Integer, nullable=True)

    created_at   = Column(DateTime, default=now, nullable=False)
    completed_at = Column(DateTime, nullable=True)

    proyecto = relationship("ProyectoDB", back_populates="jobs")

    @property
    def agentes_completados(self) -> list:
        return json.loads(self._agentes_completados or "[]")

    @agentes_completados.setter
    def agentes_completados(self, value: list):
        self._agentes_completados = json.dumps(value)


# ─── Diagnóstico (outputs del pipeline) ──────────────────────────────────────

class DiagnosticoDB(Base):
    __tablename__ = "diagnosticos"

    id          = Column(String(36), primary_key=True, default=gen_uuid)
    proyecto_id = Column(String(36), ForeignKey("proyectos.id"), nullable=False,
                         unique=True, index=True)
    job_id      = Column(String(36), ForeignKey("jobs.id"), nullable=False)

    # Todos los outputs de agentes guardados como JSON string
    # (evitar JSONB para portabilidad SQLite)
    dolores_json       = Column(Text, nullable=True)
    sistemas_json      = Column(Text, nullable=True)
    stakeholders_json  = Column(Text, nullable=True)
    iniciativas_json   = Column(Text, nullable=True)
    gaps_json          = Column(Text, nullable=True)
    validacion_json    = Column(Text, nullable=True)
    orquestador_json   = Column(Text, nullable=True)
    madurez_json       = Column(Text, nullable=True)
    cuestionario_json  = Column(Text, nullable=True)

    generated_at = Column(DateTime, default=now, nullable=False)
    updated_at   = Column(DateTime, default=now, onupdate=now, nullable=False)

    proyecto = relationship("ProyectoDB", back_populates="diagnostico")


# ─── Cuestionario ─────────────────────────────────────────────────────────────

class PreguntaDB(Base):
    __tablename__ = "preguntas"

    id          = Column(String(36), primary_key=True, default=gen_uuid)
    proyecto_id = Column(String(36), ForeignKey("proyectos.id"), nullable=False, index=True)

    texto     = Column(Text, nullable=False)
    area      = Column(String(200), nullable=True)
    cuadrante = Column(String(50), nullable=True)
    fuente    = Column(String(50), nullable=False)   # usuario | ia | biblioteca_industria
    prioridad = Column(String(20), default="Media")

    respondida          = Column(Boolean, default=False, nullable=False)
    respuesta_extraida  = Column(Text, nullable=True)
    cita_textual        = Column(Text, nullable=True)
    confianza_respuesta = Column(String(50), nullable=True)

    orden      = Column(Integer, default=0)
    created_at = Column(DateTime, default=now, nullable=False)

    proyecto = relationship("ProyectoDB", back_populates="preguntas")

    __table_args__ = (
        Index("ix_preguntas_proyecto_fuente", "proyecto_id", "fuente"),
    )


# ─── Audit Log ────────────────────────────────────────────────────────────────

class AuditLogDB(Base):
    """
    Registro de todas las acciones importantes del sistema.
    Quién hizo qué, cuándo y desde dónde.
    """
    __tablename__ = "audit_logs"

    id         = Column(String(36), primary_key=True, default=gen_uuid)
    user_id    = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    accion     = Column(String(100), nullable=False, index=True)  # ej: "proyecto.create"
    recurso_id = Column(String(36), nullable=True)
    ip_address = Column(String(45), nullable=True)               # IPv4 o IPv6
    user_agent = Column(String(500), nullable=True)
    _detalles  = Column("detalles", Text, nullable=True)          # JSON extra

    created_at = Column(DateTime, default=now, nullable=False, index=True)

    user = relationship("UserDB", back_populates="audit_logs")

    @property
    def detalles(self) -> dict:
        return json.loads(self._detalles or "{}")

    @detalles.setter
    def detalles(self, value: dict):
        self._detalles = json.dumps(value, ensure_ascii=False)
