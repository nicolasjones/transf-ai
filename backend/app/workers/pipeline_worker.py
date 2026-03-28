"""
app/workers/pipeline_worker.py — Celery task para el pipeline.

El pipeline corre en background para no bloquear el servidor HTTP.
El progreso se publica en Redis para que el WebSocket lo transmita al frontend.

Flujo:
  1. FastAPI endpoint encola este task → devuelve job_id al cliente
  2. Celery worker corre run_pipeline_task en background
  3. En cada fase, actualiza el job en la DB y publica en Redis
  4. WebSocket /ws/jobs/{job_id} escucha Redis y reenvía al frontend
"""

import json
import os
import asyncio
import structlog
from datetime import datetime, timezone
from celery import Celery
from celery.utils.log import get_task_logger

logger = structlog.get_logger()
task_logger = get_task_logger(__name__)

# ─── Celery app ───────────────────────────────────────────────────────────────

celery_app = Celery(
    "transf_ai",
    broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    backend=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,           # No ack hasta que la tarea completa (más seguro)
    worker_prefetch_multiplier=1,  # Un job a la vez por worker (el pipeline es pesado)
    task_soft_time_limit=600,      # 10 minutos de soft limit
    task_time_limit=720,           # 12 minutos de hard limit
)


# ─── Helpers de progreso ──────────────────────────────────────────────────────

def publish_progress(redis_client, job_id: str, data: dict):
    """Publica progreso en Redis para que el WebSocket lo transmita."""
    key = f"job:progress:{job_id}"
    redis_client.setex(key, 3600, json.dumps(data))  # Expira en 1 hora
    # También publicar en un canal pub/sub para WebSocket
    redis_client.publish(f"job:{job_id}", json.dumps(data))


def update_job_db(db, job_id: str, **kwargs):
    """Actualiza el job en la DB con los campos dados."""
    from app.models.db import JobDB
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if job:
        for key, value in kwargs.items():
            setattr(job, key, value)
        db.commit()


# ─── Pipeline phases ──────────────────────────────────────────────────────────

PIPELINE_PHASES = [
    {"nombre": "Preparando el análisis...",         "agente": None,            "progreso": 5},
    {"nombre": "Analizando dolores y fricciones...", "agente": "dolores",       "progreso": 20},
    {"nombre": "Mapeando sistemas existentes...",    "agente": "sistemas",      "progreso": 35},
    {"nombre": "Perfilando stakeholders...",         "agente": "stakeholders",  "progreso": 45},
    {"nombre": "Respondiendo cuestionario...",       "agente": "cuestionario",  "progreso": 55},
    {"nombre": "Generando iniciativas...",           "agente": "iniciativas",   "progreso": 65},
    {"nombre": "Detectando gaps del diagnóstico...", "agente": "gaps",          "progreso": 75},
    {"nombre": "Validando confianza de outputs...",  "agente": "validador",     "progreso": 82},
    {"nombre": "Sintetizando el diagnóstico...",     "agente": "orquestador",   "progreso": 90},
    {"nombre": "Generando artefactos...",            "agente": "artefactos",    "progreso": 95},
    {"nombre": "Calculando madurez digital...",      "agente": "madurez",       "progreso": 98},
    {"nombre": "Diagnóstico completado",             "agente": None,            "progreso": 100},
]


# ─── Celery Task ──────────────────────────────────────────────────────────────

@celery_app.task(
    bind=True,
    name="transf_ai.run_pipeline",
    max_retries=1,
    default_retry_delay=30,
)
def run_pipeline_task(
    self,
    job_id: str,
    proyecto_id: str,
    user_id: str,
    transcripcion_ids: list[str],
    agentes: list[str],
):
    return execute_pipeline(job_id, proyecto_id, user_id, transcripcion_ids, agentes)


def execute_pipeline(
    job_id: str,
    proyecto_id: str,
    user_id: str,
    transcripcion_ids: list[str],
    agentes: list[str],
):
    """
    Función core que corre el pipeline completo.
    Puede ser llamada vía Celery o BackgroundTasks.
    """
    import redis as redis_lib
    from app.core.database import SessionLocal
    from app.models.db import JobEstadoDB, ProyectoDB, DiagnosticoDB, TranscripcionDB, PreguntaDB

    redis_client = redis_lib.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))

    # Sesión de DB para el worker local a este thread
    db = SessionLocal()

    log = logger.bind(job_id=job_id, proyecto_id=proyecto_id)

    def progress(fase: str, progreso: int, agente: str | None = None):
        """Helper para actualizar progreso en DB y Redis simultáneamente."""
        update_job_db(
            db, job_id,
            fase_actual=fase,
            progreso=progreso,
            estado=JobEstadoDB.corriendo,
        )
        publish_progress(redis_client, job_id, {
            "type": "progress",
            "fase": fase,
            "porcentaje": progreso,
            "agente": agente,
        })

    def agent_done(agente: str, duracion_ms: int):
        """Notifica que un agente completó."""
        from app.models.db import JobDB
        job = db.query(JobDB).filter(JobDB.id == job_id).first()
        if job:
            completados = job.agentes_completados
            completados.append(agente)
            job.agentes_completados = completados
            db.commit()

        publish_progress(redis_client, job_id, {
            "type": "agent_done",
            "agente": agente,
            "duracion_ms": duracion_ms,
        })

    try:
        log.info("pipeline_task_start")
        update_job_db(db, job_id, estado=JobEstadoDB.corriendo)

        # ── Cargar datos del proyecto ────────────────────────────────────
        progress("Cargando datos del proyecto...", 5)

        proyecto = db.query(ProyectoDB).filter(ProyectoDB.id == proyecto_id).first()
        if not proyecto:
            raise ValueError(f"Proyecto {proyecto_id} no encontrado")

        # Cargar transcripciones
        query = db.query(TranscripcionDB).filter(
            TranscripcionDB.proyecto_id == proyecto_id
        )
        if transcripcion_ids:
            query = query.filter(TranscripcionDB.id.in_(transcripcion_ids))

        transcripciones = query.all()
        if not transcripciones:
            raise ValueError("El proyecto no tiene transcripciones para analizar")

        # Desencriptar y concatenar transcripciones
        from app.core.security import decrypt_sensitive
        texto_completo = "\n\n---\n\n".join([
            f"[Reunión: {t.area or 'General'} | {t.fecha_reunion or 'Sin fecha'}]\n"
            + decrypt_sensitive(t.contenido_encriptado)
            for t in transcripciones
        ])

        log.info("pipeline_transcriptions_loaded", count=len(transcripciones))

        # ── Correr el pipeline ────────────────────────────────────────────
        from app.core.llm import get_llm_provider
        from app.pipeline.pipeline import Pipeline
        from app.utils.models import ProyectoContexto

        llm_provider = get_llm_provider()

        contexto = ProyectoContexto(
            nombre_cliente=proyecto.nombre_cliente,
            industria=proyecto.industria,
            tamano=proyecto.tamano,
            objetivo=proyecto.objetivo,
            restricciones=proyecto.restricciones,
            prioridades=proyecto.prioridades,
            areas_entrevistadas=proyecto.areas_entrevistadas,
            areas_pendientes=proyecto.areas_pendientes,
        )

        pipeline = Pipeline(
            llm_provider=llm_provider,
            on_phase_start=lambda fase, prog, agente: progress(fase, prog, agente),
            on_agent_done=lambda agente, ms: agent_done(agente, ms),
        )
        pipeline.setup(contexto, texto_completo)

        # ── Cargar cuestionario previo si existe ────────────────────────
        preguntas_db = db.query(PreguntaDB).filter(PreguntaDB.proyecto_id == proyecto_id).all()
        cuestionario_data = [
            {"id": p.id, "texto": p.texto, "area": p.area}
            for p in preguntas_db
        ] if preguntas_db else None

        import time
        start_time = time.time()

        # Correr el pipeline de forma sincrónica en el worker
        state = asyncio.run(pipeline.run_all(cuestionario_previo=cuestionario_data))

        elapsed_ms = int((time.time() - start_time) * 1000)
        log.info("pipeline_completed", elapsed_ms=elapsed_ms, errors=len(state.errores))

        # ── Guardar resultados en la DB ───────────────────────────────────
        progress("Guardando resultados...", 97)

        # Renueva la conexión DB — puede estar stale tras 5-10 min de pipeline LLM
        db.close()
        db = SessionLocal()

        diagnostico = db.query(DiagnosticoDB).filter(
            DiagnosticoDB.proyecto_id == proyecto_id
        ).first()

        if not diagnostico:
            diagnostico = DiagnosticoDB(
                proyecto_id=proyecto_id,
                job_id=job_id,
            )
            db.add(diagnostico)

        # Guardar cada output como JSON string
        if state.dolores:
            diagnostico.dolores_json = state.dolores.model_dump_json()
        if state.sistemas:
            diagnostico.sistemas_json = state.sistemas.model_dump_json()
        if state.stakeholders:
            diagnostico.stakeholders_json = state.stakeholders.model_dump_json()
        if state.iniciativas:
            diagnostico.iniciativas_json = state.iniciativas.model_dump_json()
        if state.gaps:
            diagnostico.gaps_json = state.gaps.model_dump_json()
        if state.validador:
            diagnostico.validacion_json = state.validador.model_dump_json()
        if state.orquestador:
            diagnostico.orquestador_json = state.orquestador.model_dump_json()
        if state.madurez:
            diagnostico.madurez_json = state.madurez.model_dump_json()
        if state.cuestionario:
            diagnostico.cuestionario_json = state.cuestionario.model_dump_json()

            # Actualizar tabla de preguntas individualmente
            respuestas_map = {r.pregunta_id: r for r in state.cuestionario.respuestas}
            for p_db in preguntas_db:
                if p_db.id in respuestas_map:
                    resp = respuestas_map[p_db.id]
                    p_db.respondida = (resp.estado == "respondida")
                    p_db.respuesta_extraida = resp.respuesta_extraida
                    p_db.cita_textual = resp.cita_textual
                    p_db.confianza_respuesta = resp.confianza.value if resp.confianza else None

        diagnostico.generated_at = datetime.now(timezone.utc)
        db.commit()

        # ── Finalizar el job ─────────────────────────────────────────────
        update_job_db(
            db, job_id,
            estado=JobEstadoDB.completado,
            progreso=100,
            fase_actual="Diagnóstico completado",
            completed_at=datetime.now(timezone.utc),
            tokens_consumidos=state.tokens_consumidos,
        )

        # Actualizar estado del proyecto — re-query desde la sesión actual
        # (el objeto anterior quedó detachado al renovar la sesión)
        proyecto_final = db.query(ProyectoDB).filter(ProyectoDB.id == proyecto_id).first()
        if proyecto_final:
            proyecto_final.estado = "completado"
        db.commit()

        publish_progress(redis_client, job_id, {
            "type": "completed",
            "job_id": job_id,
            "tokens_consumidos": state.tokens_consumidos,
        })

        log.info("pipeline_task_success", tokens=state.tokens_consumidos)
        return {"status": "completed", "job_id": job_id}

    except Exception as exc:
        log.error("pipeline_task_failed", error=str(exc), exc_info=True)

        # Detectar si el error es por rate limit agotado
        from app.core.llm import RateLimitError
        is_rate_limit = isinstance(exc, RateLimitError)
        error_message = str(exc)[:1000]
        if is_rate_limit:
            error_message = "[RATE_LIMIT_EXHAUSTED] " + error_message

        # Usar una sesión fresca para el update de error — la sesión principal
        # puede estar en estado inválido si el error fue durante un commit.
        try:
            with SessionLocal() as error_db:
                update_job_db(
                    error_db, job_id,
                    estado=JobEstadoDB.fallido,
                    error_message=error_message,
                    completed_at=datetime.now(timezone.utc),
                )
        except Exception as db_exc:
            log.error("pipeline_error_db_update_failed", error=str(db_exc))

        # Siempre publicar el error en Redis aunque falle el DB update
        publish_progress(redis_client, job_id, {
            "type": "error",
            "message": error_message[:200],
            "rate_limit": is_rate_limit,
        })

        raise

    finally:
        db.close()
