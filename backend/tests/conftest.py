"""
conftest.py — Fixtures compartidas para todos los tests.

Arquitectura de fixtures:
  - mock_llm_provider: reemplaza el LLM real con respuestas predefinidas
  - db_session: SQLite en memoria para tests de integración
  - async_client: cliente HTTP con servidor levantado para e2e
  - sample_transcripcion: texto de ejemplo para tests de agentes
"""

import pytest
import json
from unittest.mock import AsyncMock, MagicMock
from httpx import AsyncClient, ASGITransport
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# ─── Mock del LLM Provider ────────────────────────────────────────────────────

class MockLLMProvider:
    """
    Reemplaza el LLM real en tests.
    Devuelve JSONs válidos predefinidos para cada tipo de agente.
    Permite testear schema, lógica de pipeline y parsing sin costo ni latencia.
    """

    def __init__(self, responses: dict | None = None):
        self.responses = responses or {}
        self.call_count = 0
        self.calls = []

    @property
    def model_name(self) -> str:
        return "mock-llm-test"

    async def complete(self, system: str, user: str) -> str:
        self.call_count += 1
        self.calls.append({"system": system[:100], "user": user[:100]})

        # Detectar tipo de agente por frases únicas del system prompt
        sl = system.lower()
        if "business cases accionables" in sl:
            return self._iniciativas_response()
        elif "especialista en evaluación de madurez" in sl:
            return self._madurez_response()
        elif "auditorías de madurez" in sl:
            return self._gaps_response()
        elif "gestión del cambio" in sl:
            return self._stakeholders_response()
        elif "analista senior de transformación digital" in sl:
            return self._dolor_response()
        elif "arquitecto de soluciones" in sl:
            return self._sistemas_response()
        elif "revisor crítico" in sl:
            return self._validador_response()
        elif "firma el informe" in sl:
            return self._orquestador_response()
        else:
            return json.dumps({"resultado": "mock response"})

    def _dolor_response(self) -> str:
        return json.dumps({
            "proyecto": "Test Cliente",
            "area": "Ventas",
            "fecha": "2026-03-25",
            "participantes": ["Adrián (Gerente Comercial)"],
            "dolores": [
                {
                    "id": "D001",
                    "descripcion": "Los vendedores no pueden ver el stock en tiempo real",
                    "cuadrante": "Tecnología",
                    "area": "Ventas",
                    "severidad": "Alta",
                    "confianza": "Probable",
                    "frecuencia_en_transcripcion": 3,
                    "quien_lo_menciono": ["Adrián (Gerente Comercial)"],
                    "cita_textual": "muchas veces prometo algo que después no tenemos",
                    "timestamp_aproximado": None,
                    "sistemas_involucrados": ["Bejerman"],
                    "workaround_actual": "Llaman al depósito por WhatsApp"
                }
            ],
            "gaps_detectados": [
                {
                    "area_sin_cobertura": "Gestión de cobranzas",
                    "razon": "Proceso crítico no mencionado",
                    "pregunta_sugerida": "¿Cómo hacen el seguimiento de facturas vencidas?",
                    "prioridad": "Alta"
                }
            ],
            "resumen_ejecutivo": "La empresa tiene problemas de visibilidad de stock que impactan las ventas."
        })

    def _sistemas_response(self) -> str:
        return json.dumps({
            "sistemas": [
                {
                    "id": "S001",
                    "nombre": "Bejerman",
                    "tipo": "ERP",
                    "area_principal": "Administración",
                    "areas_que_lo_usan": ["Administración", "Stock"],
                    "limitaciones_mencionadas": ["No tiene API", "Solo funciona en la oficina"],
                    "dependencia_persona": None,
                    "confianza": "Probable",
                    "cita_evidencia": "todo pasa por Bejerman pero nadie más que admin lo usa"
                }
            ],
            "integraciones": [],
            "sistemas_ausentes_esperados": [
                {
                    "sistema": "CRM",
                    "razon": "No tienen gestión de clientes centralizada"
                }
            ]
        })

    def _stakeholders_response(self) -> str:
        return json.dumps({
            "stakeholders": [
                {
                    "nombre": "Adrián",
                    "rol_declarado": "Gerente Comercial",
                    "rol_real_estimado": "Influencer clave",
                    "disposicion_al_cambio": "Alta",
                    "confianza_en_disposicion": "Probable",
                    "nivel_frustracion_actual": "Alta",
                    "señales_detectadas": ["Propone soluciones proactivamente"],
                    "temas_sensibles": [],
                    "influencia_sobre": ["Equipo de ventas"],
                    "cita_reveladora": "yo ya sé lo que necesitamos",
                    "recomendacion_change_mgmt": "Involucrar en el diseño de la solución"
                }
            ],
            "dinamicas_grupales": [],
            "riesgos_cambio": []
        })

    def _iniciativas_response(self) -> str:
        return json.dumps({
            "iniciativas": [
                {
                    "id": "I001",
                    "nombre": "Portal de Stock en Tiempo Real",
                    "dolor_que_resuelve": "D001",
                    "descripcion_ejecutiva": "Vista web del stock de Bejerman para ventas",
                    "tipo_solucion": "Integración/API",
                    "sistemas_involucrados": ["S001"],
                    "impacto_estimado": {
                        "area": "Ventas",
                        "descripcion": "Elimina consultas manuales al depósito",
                        "valor_cuantificable": "Tiempo ahorrado × vendedores × cotizaciones",
                        "nivel": "Alta"
                    },
                    "complejidad": "Media",
                    "es_quick_win": True,
                    "prerequisitos": ["Confirmar que Bejerman tiene API"],
                    "riesgos": ["Bejerman puede no tener API"],
                    "esfuerzo_estimado": "4-8 semanas",
                    "confianza": "Probable",
                    "fuente": "D001 - mencionado 3 veces en reunión de ventas"
                }
            ],
            "roadmap_sugerido": {
                "quick_wins": ["I001"],
                "proyectos_estrategicos": [],
                "pendientes_validacion": [],
                "descartados": []
            }
        })

    def _madurez_response(self) -> str:
        return json.dumps({
            "dimensiones": [
                {
                    "nombre": "Procesos",
                    "nivel_actual": 2,
                    "nivel_objetivo": 4,
                    "justificacion": "Procesos manuales predominan, sin documentación formal.",
                    "evidencias": ["Uso de WhatsApp para comunicación de stock"]
                },
                {
                    "nombre": "Tecnología",
                    "nivel_actual": 2,
                    "nivel_objetivo": 4,
                    "justificacion": "ERP subutilizado, sin APIs ni integraciones.",
                    "evidencias": ["Bejerman solo accesible en oficina"]
                },
                {
                    "nombre": "Datos",
                    "nivel_actual": 1,
                    "nivel_objetivo": 3,
                    "justificacion": "Sin dashboards ni reportes automatizados.",
                    "evidencias": ["Decisiones basadas en memoria, no datos"]
                },
                {
                    "nombre": "Personas",
                    "nivel_actual": 3,
                    "nivel_objetivo": 4,
                    "justificacion": "Equipo dispuesto al cambio pero sin capacitación digital.",
                    "evidencias": ["Alta disposición al cambio en ventas"]
                },
                {
                    "nombre": "Cultura digital",
                    "nivel_actual": 2,
                    "nivel_objetivo": 3,
                    "justificacion": "Cultura reactiva, no proactiva ante la tecnología.",
                    "evidencias": ["Baja iniciativa en automatización"]
                }
            ],
            "nivel_global": 2.0,
            "interpretacion": "La empresa está en etapa inicial-reactiva de madurez digital.",
            "prioridad_mejora": "Tecnología",
            "razon_prioridad": "El ERP subutilizado es el freno principal para las otras dimensiones.",
            "hoja_de_ruta_madurez": "1) Integrar Bejerman con ventas. 2) Crear dashboards. 3) Capacitar equipos."
        })

    def _gaps_response(self) -> str:
        return json.dumps({
            "cobertura_actual": {
                "areas_cubiertas": ["Ventas"],
                "areas_no_cubiertas": ["RRHH", "TI", "Finanzas"],
                "porcentaje_estimado_cobertura": 25
            },
            "gaps_criticos": [
                {
                    "tipo": "Área no cubierta",
                    "descripcion": "No se entrevistó al área de TI",
                    "por_que_importa": "Cualquier iniciativa técnica necesita su buy-in",
                    "pregunta_de_seguimiento": "¿Quién es el responsable técnico interno?",
                    "area_a_entrevistar": "TI / Sistemas",
                    "urgencia": "Alta"
                }
            ],
            "contradicciones_detectadas": [],
            "proximas_entrevistas_recomendadas": [
                {
                    "area": "TI / Sistemas",
                    "prioridad": 1,
                    "temas_clave": ["Capacidad técnica", "Restricciones de integración"],
                    "duracion_estimada": "60 min"
                }
            ]
        })

    def _validador_response(self) -> str:
        return json.dumps({
            "validaciones": [
                {
                    "item_id": "D001",
                    "confianza_original": "Probable",
                    "confianza_revisada": "Confirmado",
                    "razon": "Mencionado 3 veces por 2 personas distintas",
                    "flag_consultor": None
                }
            ],
            "items_contradictorios": [],
            "resumen_confianza": {
                "confirmados": 1,
                "probables": 0,
                "inferidos": 0,
                "especulativos": 0,
                "contradictorios": 0,
                "flags_pendientes": 0
            }
        })

    def _orquestador_response(self) -> str:
        return json.dumps({
            "diagnostico_ejecutivo": {
                "situacion_actual": "La empresa opera con tecnología que frena su crecimiento.",
                "patrones_detectados": "Datos que existen pero no son accesibles en tiempo real.",
                "oportunidades_priorizadas": "Portal de stock como quick win principal.",
                "proximos_pasos": "Entrevista técnica con TI para validar capacidades de Bejerman."
            },
            "decisiones_pendientes_consultor": [
                {
                    "decision": "¿Incluir CRM en el roadmap?",
                    "contexto": "La necesidad existe pero ningún stakeholder la priorizó.",
                    "opciones": ["Incluir en fase 2", "Excluir del scope"],
                    "informacion_faltante": "Presupuesto disponible"
                }
            ]
        })


@pytest.fixture
def mock_llm():
    """LLM mock para tests unitarios — sin llamadas reales, sin costo."""
    return MockLLMProvider()


@pytest.fixture
def mock_llm_custom():
    """LLM mock configurable para casos específicos."""
    def factory(responses: dict):
        return MockLLMProvider(responses=responses)
    return factory


# ─── Base de datos en memoria ─────────────────────────────────────────────────

@pytest.fixture
def db_engine():
    """SQLite en memoria para tests de integración."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False}
    )
    from app.models.db import Base
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(db_engine):
    """Sesión de DB con rollback automático después de cada test."""
    SessionLocal = sessionmaker(bind=db_engine)
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


# ─── Transcripciones de ejemplo ───────────────────────────────────────────────

@pytest.fixture
def transcripcion_distribucion():
    """Transcripción de ejemplo para empresa de distribución."""
    return """
[Participantes: Diego (Consultor), Adrián (Gerente Comercial), Laura (Administración)]

Diego: Contame cómo es el día a día del equipo de ventas.

Adrián: El principal problema es que cuando un cliente nos llama para cotizar, 
no sabemos en tiempo real qué hay en stock. Tenemos que llamar al depósito por WhatsApp.
Muchas veces prometo algo que después no tenemos y eso nos hace quedar mal.

Diego: ¿Cómo lo manejan hoy?

Adrián: Tenemos un grupo de WhatsApp. No hay ningún sistema. Bejerman tiene la info 
pero nadie más que admin sabe usarlo, y hay que estar en la oficina para entrar.

Laura: Bejerman se actualiza, el problema es el acceso. Pero los datos están.

Adrián: Para nosotros es lo mismo que si no existiera.
"""


@pytest.fixture
def transcripcion_manufactura():
    """Transcripción de ejemplo para empresa manufacturera."""
    return """
[Participantes: Diego (Consultor), Carlos (Jefe de Planta), Ana (Calidad)]

Diego: ¿Cómo planifican la producción semana a semana?

Carlos: La verdad que el plan lo armo yo de memoria basándome en los pedidos. 
No tenemos un sistema formal. A veces quedamos cortos de materia prima.

Diego: ¿Y el control de calidad cómo lo documentan?

Ana: Lo anotamos en papel. Si hay un reclamo después no podemos saber de qué lote viene.
Eso es un problema cuando los clientes grandes nos piden trazabilidad.
"""


@pytest.fixture
def proyecto_data():
    """Datos de proyecto de ejemplo para tests."""
    return {
        "nombre_cliente": "Test SA",
        "industria": "distribucion_logistica",
        "objetivo": "Identificar oportunidades de mejora",
        "restricciones": [],
        "prioridades": [],
        "areas_pendientes": ["Ventas", "Logística"]
    }

# ─── HTTP client fixture ──────────────────────────────────────────────────────

@pytest.fixture
async def async_client(db_session):
    from httpx import AsyncClient, ASGITransport
    from app.main import app
    from app.core.database import get_db

    app.dependency_overrides[get_db] = lambda: db_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()

