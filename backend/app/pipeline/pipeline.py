"""
app/pipeline/pipeline.py — Orquestador del pipeline de 11 agentes.

Fases:
  FASE 0 (opcional): Cuestionario modo-responder
  FASE 1 (paralelo): Dolores + Sistemas + Stakeholders
  FASE 2: Iniciativas
  FASE 3: Gaps
  FASE 4: Validador
  FASE 5: Orquestador
  FASE 6 (paralelo): Artefactos + Madurez
"""

import asyncio
import time
import json
import structlog
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Optional

from app.core.llm import LLMProvider
from app.utils.models import (
    ProyectoContexto,
    OutputDolores, OutputSistemas, OutputStakeholders,
    OutputIniciativas, OutputGaps, OutputValidador, OutputOrquestador,
    OutputMadurez, OutputRespuestaCuestionario,
)

logger = structlog.get_logger()


@dataclass
class PipelineState:
    proyecto: ProyectoContexto = None
    transcripcion: str = ""

    dolores:      OutputDolores      = None
    sistemas:     OutputSistemas     = None
    stakeholders: OutputStakeholders = None
    iniciativas:  OutputIniciativas  = None
    gaps:         OutputGaps         = None
    validador:    OutputValidador    = None
    orquestador:  OutputOrquestador  = None
    madurez:      OutputMadurez      = None
    cuestionario: OutputRespuestaCuestionario = None

    tokens_consumidos: int = 0
    errores: list = field(default_factory=list)
    timestamp_inicio: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class Pipeline:

    def __init__(
        self,
        llm_provider: LLMProvider,
        on_phase_start: Optional[Callable] = None,
        on_agent_done:  Optional[Callable] = None,
    ):
        self.llm = llm_provider
        self.on_phase_start = on_phase_start or (lambda *a: None)
        self.on_agent_done  = on_agent_done  or (lambda *a: None)
        self.state = PipelineState()
        self.log   = logger.bind(provider=llm_provider.model_name)

        # Lazy import agentes para evitar imports circulares
        self._agents = None

    def _get_agents(self):
        if self._agents is None:
            from app.agents.agents import (
                AgenteDolores, AgenteSistemas, AgenteStakeholders,
                AgenteIniciativas, AgenteGaps, AgenteValidador,
                AgenteOrquestador, AgenteCuestionarioGenerar, AgenteCuestionarioResponder,
                AgenteMadurez, AgenteArtefactos,
            )
            self._agents = {
                "dolores":      AgenteDolores(self.llm),
                "sistemas":     AgenteSistemas(self.llm),
                "stakeholders": AgenteStakeholders(self.llm),
                "iniciativas":  AgenteIniciativas(self.llm),
                "gaps":         AgenteGaps(self.llm),
                "validador":    AgenteValidador(self.llm),
                "orquestador":  AgenteOrquestador(self.llm),
                "cuestionario_gen": AgenteCuestionarioGenerar(self.llm),
                "cuestionario_res": AgenteCuestionarioResponder(self.llm),
                "madurez":      AgenteMadurez(self.llm),
                "artefactos":   AgenteArtefactos(self.llm),
            }
        return self._agents

    def setup(self, proyecto: ProyectoContexto, transcripcion: str):
        self.state.proyecto      = proyecto
        self.state.transcripcion = transcripcion

    def _vars_base(self, extra: dict | None = None) -> dict:
        p = self.state.proyecto
        base = {
            "NOMBRE_CLIENTE":      p.nombre_cliente,
            "INDUSTRIA":           p.industria,
            "OBJETIVO":            p.objetivo,
            "TAMANO":              p.tamano or "No especificado",
            "RESTRICCIONES":       json.dumps(p.restricciones, ensure_ascii=False),
            "PRIORIDADES":         json.dumps(p.prioridades, ensure_ascii=False),
            "AREAS_ENTREVISTADAS": json.dumps(p.areas_entrevistadas, ensure_ascii=False),
            "AREAS_PENDIENTES":    json.dumps(p.areas_pendientes, ensure_ascii=False),
            "SISTEMAS_PREVIOS":    json.dumps(p.sistemas_previos, ensure_ascii=False),
            "PERFILES_PREVIOS":    json.dumps(p.perfiles_previos, ensure_ascii=False),
            "TRANSCRIPCION":       self.state.transcripcion,
            "AREA":                p.areas_entrevistadas[-1] if p.areas_entrevistadas else "General",
            "FECHA":               datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        }
        if extra:
            base.update(extra)
        return base

    def _serialize(self, obj) -> str:
        if obj is None:
            return "No disponible"
        if hasattr(obj, "model_dump_json"):
            return obj.model_dump_json(indent=2)
        return json.dumps(obj, ensure_ascii=False, indent=2)

    async def _run_agent(self, nombre: str, agente, variables: dict):
        start = time.time()
        try:
            result = await agente.run(variables)
            elapsed = int((time.time() - start) * 1000)
            self.on_agent_done(nombre, elapsed)
            self.log.info("agent_done", agent=nombre, ms=elapsed)
            return result
        except Exception as e:
            # Loguear el error real para poder diagnosticar en Docker
            self.log.error("agent_execution_failed", agent=nombre, error=str(e))
            self.state.errores.append(f"Agente '{nombre}' falló: {str(e)}")
            return None

    async def run_all(self, cuestionario_previo: list[dict] | None = None) -> PipelineState:
        assert self.state.proyecto,      "Llamá setup() antes de run_all()"
        assert self.state.transcripcion, "La transcripción no puede estar vacía"

        agents = self._get_agents()
        vars_base = self._vars_base()

        # ── FASE 1: Paralelo ─────────────────────────────────────────────
        self.on_phase_start("Analizando transcripción...", 10, None)

        # --- Ejecución Secuencial (para evitar 429 en Groq Free Tier) ---
        # Si fuera Claude en prod, se podría usar gather
        self.state.dolores      = await self._run_agent("dolores",      agents["dolores"],      vars_base)
        self.state.sistemas     = await self._run_agent("sistemas",     agents["sistemas"],     vars_base)
        self.state.stakeholders = await self._run_agent("stakeholders", agents["stakeholders"], vars_base)

        # ── FASE 1.5: Cuestionario (Responder) ───────────────────────────
        if cuestionario_previo:
            self.on_phase_start("Respondiendo cuestionario...", 45, "cuestionario")
            self.state.cuestionario = await self._run_agent(
                "cuestionario", agents["cuestionario_res"],
                self._vars_base({
                    "CUESTIONARIO": json.dumps(cuestionario_previo, ensure_ascii=False),
                })
            )
        else:
            self.log.info("pipeline_skip_questionnaire", reason="no_prior_questions")

        # ── FASE 2: Iniciativas ───────────────────────────────────────────
        self.on_phase_start("Generando iniciativas...", 50, "iniciativas")
        self.state.iniciativas = await self._run_agent(
            "iniciativas", agents["iniciativas"],
            self._vars_base({
                "DOLORES":  self._serialize(self.state.dolores),
                "SISTEMAS": self._serialize(self.state.sistemas),
            })
        )

        # ── FASE 3: Gaps ──────────────────────────────────────────────────
        self.on_phase_start("Detectando gaps...", 65, "gaps")
        self.state.gaps = await self._run_agent(
            "gaps", agents["gaps"],
            self._vars_base({
                "DOLORES_ACUMULADOS":  self._serialize(self.state.dolores),
                "SISTEMAS_MAPEADOS":   self._serialize(self.state.sistemas),
                "REUNIONES_REALIZADAS": ", ".join(self.state.proyecto.areas_entrevistadas) or "1 reunión",
            })
        )

        # ── FASE 4: Validador ─────────────────────────────────────────────
        self.on_phase_start("Validando confianza...", 75, "validador")
        self.state.validador = await self._run_agent(
            "validador", agents["validador"],
            self._vars_base({
                "OUTPUT_DOLORES":     self._serialize(self.state.dolores),
                "OUTPUT_SISTEMAS":    self._serialize(self.state.sistemas),
                "OUTPUT_INICIATIVAS": self._serialize(self.state.iniciativas),
            })
        )

        # ── FASE 5: Orquestador ───────────────────────────────────────────
        self.on_phase_start("Sintetizando diagnóstico...", 85, "orquestador")
        self.state.orquestador = await self._run_agent(
            "orquestador", agents["orquestador"],
            self._vars_base({
                "DOLORES_VALIDADOS":     self._serialize(self.state.dolores),
                "SISTEMAS_VALIDADOS":    self._serialize(self.state.sistemas),
                "STAKEHOLDERS":          self._serialize(self.state.stakeholders),
                "INICIATIVAS_VALIDADAS": self._serialize(self.state.iniciativas),
                "OUTPUT_VALIDADOR":      self._serialize(self.state.validador),
                "OUTPUT_GAPS":           self._serialize(self.state.gaps),
            })
        )

        # ── FASE 6: Madurez ───────────────────────────────────────────────
        self.on_phase_start("Calculando madurez digital...", 93, "madurez")
        madurez_raw = await self._run_agent(
            "madurez", agents["madurez"],
            self._vars_base({
                "DOLORES":      self._serialize(self.state.dolores),
                "SISTEMAS":     self._serialize(self.state.sistemas),
                "STAKEHOLDERS": self._serialize(self.state.stakeholders),
                "INICIATIVAS":  self._serialize(self.state.iniciativas),
                "GAPS":         self._serialize(self.state.gaps),
                "ORQUESTADOR":  self._serialize(self.state.orquestador),
            })
        )
        self.state.madurez = madurez_raw

        self.on_phase_start("Diagnóstico completado", 100, None)
        self.log.info("pipeline_complete", errors=len(self.state.errores))

        return self.state
