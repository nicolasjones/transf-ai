"""
app/api/v1/endpoints/websocket.py — WebSocket para progreso del pipeline.

El frontend se conecta a ws://api.dominio.com/ws/jobs/{job_id}
y recibe mensajes en tiempo real mientras el pipeline corre.

Diseño:
  - El worker publica en Redis pub/sub canal "job:{job_id}"
  - El WebSocket se suscribe al canal y reenvía cada mensaje al cliente
  - Si el job ya terminó cuando el cliente conecta, envía el estado final
  - Timeout de 15 minutos (el pipeline nunca debería tardar más)
"""

import json
import asyncio
import os
import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.websockets import WebSocketState

logger = structlog.get_logger()

router = APIRouter()

WS_TIMEOUT_SECONDS = 900  # 15 minutos


@router.websocket("/ws/jobs/{job_id}")
async def pipeline_progress_ws(websocket: WebSocket, job_id: str):
    """
    WebSocket que transmite el progreso de un job en tiempo real.
    
    Mensajes enviados al cliente:
      { "type": "progress", "fase": "...", "porcentaje": 35, "agente": "dolores" }
      { "type": "agent_done", "agente": "dolores", "duracion_ms": 8420 }
      { "type": "completed", "job_id": "...", "tokens_consumidos": 45000 }
      { "type": "error", "message": "..." }
      { "type": "heartbeat" }  — cada 30s para mantener la conexión viva
    """
    await websocket.accept()
    log = logger.bind(job_id=job_id)
    log.info("ws_connected")

    import redis.asyncio as aioredis

    redis_client = await aioredis.from_url(
        os.getenv("REDIS_URL", "redis://localhost:6379/0")
    )
    pubsub = redis_client.pubsub()

    try:
        # Si el job ya terminó, enviar el estado final y cerrar
        final_key = f"job:progress:{job_id}"
        cached = await redis_client.get(final_key)
        if cached:
            data = json.loads(cached)
            if data.get("type") in ["completed", "error"]:
                await websocket.send_json(data)
                await websocket.close()
                return

        # Suscribirse al canal del job
        await pubsub.subscribe(f"job:{job_id}")

        # Heartbeat y listener en paralelo
        stop_event = asyncio.Event()

        async def heartbeat():
            while not stop_event.is_set():
                try:
                    await asyncio.wait_for(asyncio.shield(stop_event.wait()), timeout=30)
                except asyncio.TimeoutError:
                    pass
                if stop_event.is_set():
                    break
                if websocket.client_state == WebSocketState.CONNECTED:
                    await websocket.send_json({"type": "heartbeat"})

        async def listen_progress():
            async for message in pubsub.listen():
                if message["type"] != "message":
                    continue

                data = json.loads(message["data"])
                if websocket.client_state == WebSocketState.CONNECTED:
                    await websocket.send_json(data)
                else:
                    break

                # Cerrar cuando el job termina
                if data.get("type") in ["completed", "error"]:
                    break
            stop_event.set()  # Cancela el heartbeat cuando el listener termina

        # Correr ambas corutinas con timeout global
        try:
            await asyncio.wait_for(
                asyncio.gather(heartbeat(), listen_progress()),
                timeout=WS_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError:
            await websocket.send_json({
                "type": "error",
                "message": "Timeout: el pipeline tardó más de 15 minutos."
            })

    except WebSocketDisconnect:
        log.info("ws_disconnected_by_client")

    except Exception as e:
        log.error("ws_error", error=str(e))
        try:
            await websocket.send_json({"type": "error", "message": "Error interno"})
        except Exception:
            pass

    finally:
        await pubsub.unsubscribe(f"job:{job_id}")
        await pubsub.close()
        await redis_client.aclose()
        log.info("ws_closed")
