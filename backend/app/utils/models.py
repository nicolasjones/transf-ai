"""
app/utils/models.py — Modelos Pydantic para todos los outputs del pipeline.
Cada agente devuelve un objeto tipado — nunca strings sueltos.
"""

import unicodedata
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


def _normalize(s: str) -> str:
    """Quita acentos y convierte a minúsculas para comparación flexible."""
    return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower().strip()


class _FlexEnum(str, Enum):
    """
    Enum base con matching flexible:
    - case-insensitive
    - accent-insensitive  (Tecnologia == Tecnología)
    - name-insensitive    (TECNOLOGIA == Tecnología)
    Llamado automáticamente por Pydantic cuando no encuentra match exacto.
    """
    @classmethod
    def _missing_(cls, value):
        if not isinstance(value, str):
            return None
        v = _normalize(value)
        for member in cls:
            if _normalize(member.value) == v or _normalize(member.name) == v:
                return member
        return None


# ─── Enums ────────────────────────────────────────────────────────────────────

class Cuadrante(_FlexEnum):
    PERSONA     = "Persona"
    PROCESO     = "Proceso"
    TECNOLOGIA  = "Tecnología"
    DATOS       = "Datos"

class Severidad(_FlexEnum):
    ALTA  = "Alta"
    MEDIA = "Media"
    BAJA  = "Baja"

class Confianza(_FlexEnum):
    CONFIRMADO     = "Confirmado"
    PROBABLE       = "Probable"
    INFERIDO       = "Inferido"
    ESPECULATIVO   = "Especulativo"
    CONTRADICTORIO = "Contradictorio"

class TipoSolucion(_FlexEnum):
    RPA         = "RPA"
    INTEGRACION = "Integración/API"
    DESARROLLO  = "Desarrollo a medida"
    SAAS        = "Plataforma SaaS"
    REPORTING   = "Power BI / Reporting"
    CHANGE_MGMT = "Change Management"

class DisposicionCambio(_FlexEnum):
    ALTA  = "Alta"
    MEDIA = "Media"
    BAJA  = "Baja"

class ProyectoEstado(str, Enum):
    BORRADOR           = "borrador"
    EN_DIAGNOSTICO     = "en_diagnostico"
    PIPELINE_CORRIENDO = "pipeline_corriendo"
    COMPLETADO         = "completado"
    ARCHIVADO          = "archivado"


# ─── Agente 1: Dolores ────────────────────────────────────────────────────────

class Dolor(BaseModel):
    id: str
    descripcion: str
    cuadrante: Cuadrante
    area: str
    severidad: Severidad
    confianza: Confianza
    frecuencia_en_transcripcion: int = 1
    quien_lo_menciono: list[str]
    cita_textual: str
    timestamp_aproximado: Optional[str] = None
    sistemas_involucrados: list[str] = []
    workaround_actual: Optional[str] = None

class GapDolores(BaseModel):
    area_sin_cobertura: str
    razon: str
    pregunta_sugerida: str
    prioridad: Severidad

class OutputDolores(BaseModel):
    proyecto: str
    area: str
    fecha: str
    participantes: list[str]
    dolores: list[Dolor]
    gaps_detectados: list[GapDolores]
    resumen_ejecutivo: str


# ─── Agente 2: Sistemas As-Is ─────────────────────────────────────────────────

class DependenciaPersona(BaseModel):
    nombre: str
    rol: str
    riesgo: str

class Sistema(BaseModel):
    id: str
    nombre: str
    tipo: str
    area_principal: str
    areas_que_lo_usan: list[str] = []
    version_o_antiguedad: Optional[str] = None
    limitaciones_mencionadas: list[str] = []
    dependencia_persona: Optional[DependenciaPersona] = None
    confianza: Confianza
    cita_evidencia: str

class Integracion(BaseModel):
    de: str
    hacia: str
    tipo: str
    descripcion: str
    frecuencia: Optional[str] = None
    riesgo: Severidad

class SistemaAusente(BaseModel):
    sistema: str
    razon: str

class OutputSistemas(BaseModel):
    sistemas: list[Sistema]
    integraciones: list[Integracion]
    sistemas_ausentes_esperados: list[SistemaAusente]


# ─── Agente 3: Stakeholders ───────────────────────────────────────────────────

class Stakeholder(BaseModel):
    nombre: str
    rol_declarado: str
    rol_real_estimado: Optional[str] = None
    disposicion_al_cambio: DisposicionCambio
    confianza_en_disposicion: Confianza
    nivel_frustracion_actual: Severidad
    señales_detectadas: list[str] = []
    temas_sensibles: list[str] = []
    influencia_sobre: list[str] = []
    cita_reveladora: Optional[str] = None
    recomendacion_change_mgmt: str

class DinamicaGrupal(BaseModel):
    observacion: str
    evidencia: str
    implicancia: str

class RiesgoCambio(BaseModel):
    riesgo: str
    mitigacion_sugerida: str

class OutputStakeholders(BaseModel):
    stakeholders: list[Stakeholder]
    dinamicas_grupales: list[DinamicaGrupal]
    riesgos_cambio: list[RiesgoCambio]


# ─── Agente 4: Iniciativas ────────────────────────────────────────────────────

class ImpactoIniciativa(BaseModel):
    area: str
    descripcion: str
    valor_cuantificable: str
    nivel: Severidad

class Iniciativa(BaseModel):
    id: str
    nombre: str
    dolor_que_resuelve: str
    descripcion_ejecutiva: str
    tipo_solucion: TipoSolucion
    sistemas_involucrados: list[str] = []
    impacto_estimado: ImpactoIniciativa
    complejidad: Severidad
    es_quick_win: bool
    prerequisitos: list[str] = []
    riesgos: list[str] = []
    stakeholders_clave: list[str] = []
    esfuerzo_estimado: Optional[str] = None
    dependencias: list[str] = []
    confianza: Confianza
    fuente: str

class RoadmapSugerido(BaseModel):
    quick_wins: list[str] = []
    proyectos_estrategicos: list[str] = []
    pendientes_validacion: list[str] = []
    descartados: list[str] = []

class OutputIniciativas(BaseModel):
    iniciativas: list[Iniciativa]
    roadmap_sugerido: RoadmapSugerido


# ─── Agente 5: Gaps ───────────────────────────────────────────────────────────

class CoberturaActual(BaseModel):
    areas_cubiertas: list[str]
    areas_no_cubiertas: list[str]
    porcentaje_estimado_cobertura: int

class GapCritico(BaseModel):
    tipo: str
    descripcion: str
    por_que_importa: str
    pregunta_de_seguimiento: str
    area_a_entrevistar: str
    urgencia: Severidad

class Contradiccion(BaseModel):
    contradiccion: str
    implicancia: str
    como_resolver: str

class EntrevistaRecomendada(BaseModel):
    area: str
    prioridad: int
    temas_clave: list[str]
    duracion_estimada: str

class OutputGaps(BaseModel):
    cobertura_actual: CoberturaActual
    gaps_criticos: list[GapCritico]
    contradicciones_detectadas: list[Contradiccion]
    proximas_entrevistas_recomendadas: list[EntrevistaRecomendada]


# ─── Agente 6: Validador ──────────────────────────────────────────────────────

class ValidacionItem(BaseModel):
    item_id: str
    confianza_original: str
    confianza_revisada: Confianza
    razon: str
    flag_consultor: Optional[str] = None

class ItemContradictorio(BaseModel):
    descripcion: str
    items_afectados: list[str]
    recomendacion: str

class ResumenConfianza(BaseModel):
    confirmados: int
    probables: int
    inferidos: int
    especulativos: int
    contradictorios: int
    flags_pendientes: int

class OutputValidador(BaseModel):
    validaciones: list[ValidacionItem]
    items_contradictorios: list[ItemContradictorio]
    resumen_confianza: ResumenConfianza


# ─── Agente 7: Orquestador ────────────────────────────────────────────────────

class DecisionPendiente(BaseModel):
    decision: str
    contexto: str
    opciones: list[str]
    informacion_faltante: str

class DiagnosticoEjecutivo(BaseModel):
    situacion_actual: str
    patrones_detectados: str
    oportunidades_priorizadas: str
    proximos_pasos: str

class OutputOrquestador(BaseModel):
    diagnostico_ejecutivo: DiagnosticoEjecutivo
    decisiones_pendientes_consultor: list[DecisionPendiente]


# ─── Agente 8: Cuestionario ───────────────────────────────────────────────────

class PreguntaSugerida(BaseModel):
    texto: str
    area: Optional[str] = None
    cuadrante: Optional[Cuadrante] = None
    fuente: str  # "ia" | "biblioteca_industria"
    prioridad: Severidad
    razon: Optional[str] = None
    gap_que_cubre: Optional[str] = None

class OutputCuestionario(BaseModel):
    preguntas_ia: list[PreguntaSugerida]
    preguntas_gaps_industria: list[PreguntaSugerida]

class RespuestaPregunta(BaseModel):
    pregunta_id: str
    pregunta_texto: str
    estado: str  # "respondida" | "parcial" | "sin_respuesta"
    respuesta_extraida: Optional[str] = None
    cita_textual: Optional[str] = None
    confianza: Optional[Confianza] = None
    repregunta_sugerida: Optional[str] = None

class PreguntaSinResponder(BaseModel):
    pregunta_id: str
    pregunta_texto: str
    razon_ausencia: str
    urgencia_para_proxima: Severidad

class OutputRespuestaCuestionario(BaseModel):
    respuestas: list[RespuestaPregunta]
    preguntas_sin_responder: list[PreguntaSinResponder]
    cobertura_porcentaje: int


# ─── Agente 9: Artefactos ─────────────────────────────────────────────────────

class SeccionArtefacto(BaseModel):
    titulo: str
    contenido: str
    subsecciones: list["SeccionArtefacto"] = []

class MetadataArtefacto(BaseModel):
    destinatario: str
    version: str = "1.0"
    confidencialidad: str = "Confidencial"

class OutputArtefactos(BaseModel):
    tipo: str
    titulo: str
    fecha: str
    cliente: str
    secciones: list[SeccionArtefacto]
    metadata: MetadataArtefacto


# ─── Agente 10: Madurez Digital ───────────────────────────────────────────────

class DimensionMadurez(BaseModel):
    nombre: str
    nivel_actual: float = Field(ge=1.0, le=5.0)
    nivel_objetivo: float = Field(ge=1.0, le=5.0)
    justificacion: str
    evidencias: list[str] = []
    brechas_principales: list[str] = []
    iniciativas_relacionadas: list[str] = []

class OutputMadurez(BaseModel):
    dimensiones: list[DimensionMadurez]
    nivel_global: float = Field(ge=1.0, le=5.0)
    interpretacion: str
    prioridad_mejora: str
    razon_prioridad: str
    hoja_de_ruta_madurez: str


# ─── Contexto del proyecto ────────────────────────────────────────────────────

class ProyectoContexto(BaseModel):
    nombre_cliente: str
    industria: str
    tamano: Optional[str] = None
    objetivo: str
    restricciones: list[str] = []
    prioridades: list[str] = []
    areas_entrevistadas: list[str] = []
    areas_pendientes: list[str] = []
    sistemas_previos: list[str] = []
    perfiles_previos: list[str] = []
