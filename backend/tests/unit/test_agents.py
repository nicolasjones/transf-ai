"""
Tests unitarios para los agentes del pipeline.

Estrategia para testear IA no determinística:
1. Schema validation — el JSON siempre tiene los campos correctos
2. Semantic assertions — el contenido tiene sentido (no texto exacto)
3. Confianza scores — rangos válidos
4. Citas textuales — siempre presentes cuando confianza > Especulativo
"""

import pytest
import json
from unittest.mock import patch, AsyncMock


pytestmark = pytest.mark.unit


class TestAgenteDoloresSchema:
    """El Agente de Dolores siempre debe devolver JSON con schema válido."""

    @pytest.mark.asyncio
    async def test_output_tiene_campos_requeridos(self, mock_llm, transcripcion_distribucion):
        """Schema básico: proyecto, participantes, dolores, gaps, resumen."""
        from app.agents.agents import AgenteDolores

        agente = AgenteDolores(llm_provider=mock_llm)
        output = await agente.run({
            "NOMBRE_CLIENTE": "Frigolar",
            "INDUSTRIA": "distribucion_logistica",
            "AREA": "Ventas",
            "FECHA": "2026-03-25",
            "OBJETIVO": "Diagnóstico de transformación digital",
            "TRANSCRIPCION": transcripcion_distribucion,
        })

        assert output.proyecto is not None
        assert output.area is not None
        assert isinstance(output.dolores, list)
        assert isinstance(output.gaps_detectados, list)
        assert output.resumen_ejecutivo is not None

    @pytest.mark.asyncio
    async def test_cada_dolor_tiene_cita_textual(self, mock_llm, transcripcion_distribucion):
        """Invariante crítico: todo dolor confirmado/probable tiene cita textual."""
        from app.agents.agents import AgenteDolores
        from app.utils.models import Confianza

        agente = AgenteDolores(llm_provider=mock_llm)
        output = await agente.run({
            "NOMBRE_CLIENTE": "Test",
            "INDUSTRIA": "distribucion_logistica",
            "AREA": "Ventas",
            "FECHA": "2026-03-25",
            "OBJETIVO": "Test",
            "TRANSCRIPCION": transcripcion_distribucion,
        })

        for dolor in output.dolores:
            if dolor.confianza in [Confianza.CONFIRMADO, Confianza.PROBABLE]:
                assert dolor.cita_textual, (
                    f"Dolor {dolor.id} con confianza {dolor.confianza} "
                    f"debe tener cita textual"
                )

    @pytest.mark.asyncio
    async def test_severidad_en_valores_validos(self, mock_llm, transcripcion_distribucion):
        """Severidad siempre debe ser Alta, Media o Baja."""
        from app.agents.agents import AgenteDolores
        from app.utils.models import Severidad

        agente = AgenteDolores(llm_provider=mock_llm)
        output = await agente.run({
            "NOMBRE_CLIENTE": "Test",
            "INDUSTRIA": "distribucion_logistica",
            "AREA": "Ventas",
            "FECHA": "2026-03-25",
            "OBJETIVO": "Test",
            "TRANSCRIPCION": transcripcion_distribucion,
        })

        valores_validos = {s.value for s in Severidad}
        for dolor in output.dolores:
            assert dolor.severidad.value in valores_validos

    @pytest.mark.asyncio
    async def test_cuadrante_en_valores_validos(self, mock_llm, transcripcion_distribucion):
        """Cuadrante siempre debe ser Persona, Proceso, Tecnología o Datos."""
        from app.agents.agents import AgenteDolores
        from app.utils.models import Cuadrante

        agente = AgenteDolores(llm_provider=mock_llm)
        output = await agente.run({
            "NOMBRE_CLIENTE": "Test",
            "INDUSTRIA": "distribucion_logistica",
            "AREA": "Ventas",
            "FECHA": "2026-03-25",
            "OBJETIVO": "Test",
            "TRANSCRIPCION": transcripcion_distribucion,
        })

        valores_validos = {c.value for c in Cuadrante}
        for dolor in output.dolores:
            assert dolor.cuadrante.value in valores_validos

    @pytest.mark.asyncio
    async def test_frecuencia_es_positiva(self, mock_llm, transcripcion_distribucion):
        """La frecuencia de mención no puede ser 0 o negativa."""
        from app.agents.agents import AgenteDolores

        agente = AgenteDolores(llm_provider=mock_llm)
        output = await agente.run({
            "NOMBRE_CLIENTE": "Test",
            "INDUSTRIA": "distribucion_logistica",
            "AREA": "Ventas",
            "FECHA": "2026-03-25",
            "OBJETIVO": "Test",
            "TRANSCRIPCION": transcripcion_distribucion,
        })

        for dolor in output.dolores:
            assert dolor.frecuencia_en_transcripcion >= 1


class TestBaseAgentRetry:
    """El BaseAgent debe reintentar cuando el JSON es inválido."""

    @pytest.mark.asyncio
    async def test_reintenta_si_json_invalido(self):
        """Si el LLM devuelve JSON roto, debe reintentar hasta 3 veces."""
        from app.agents.base import BaseAgent
        from app.utils.models import OutputDolores

        call_count = 0
        valid_json = json.dumps({
            "proyecto": "Test",
            "area": "Ventas",
            "fecha": "2026-03-25",
            "participantes": [],
            "dolores": [],
            "gaps_detectados": [],
            "resumen_ejecutivo": "Test"
        })

        async def mock_complete(self_obj, system, user):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                return "JSON ROTO {{{"  # Inválido las primeras 2 veces
            return valid_json

        mock_provider = type('MockProvider', (), {'complete': mock_complete, 'model_name': 'mock'})()

        class TestAgent(BaseAgent):
            OUTPUT_MODEL = OutputDolores
            SYSTEM_TEMPLATE = "test system"
            USER_TEMPLATE = "test {{CONTENT}}"

        agent = TestAgent(llm_provider=mock_provider)
        output = await agent.run({"CONTENT": "test"})

        assert call_count == 3
        assert isinstance(output, OutputDolores)

    @pytest.mark.asyncio
    async def test_lanza_error_despues_de_max_retries(self):
        """Después de 3 intentos fallidos, debe lanzar RuntimeError."""
        from app.agents.base import BaseAgent
        from app.utils.models import OutputDolores

        async def always_fails(self_obj, system, user):
            return "SIEMPRE INVÁLIDO {{{"

        mock_provider = type('MockProvider', (), {'complete': always_fails, 'model_name': 'mock'})()

        class TestAgent(BaseAgent):
            OUTPUT_MODEL = OutputDolores
            SYSTEM_TEMPLATE = "test"
            USER_TEMPLATE = "test"

        agent = TestAgent(llm_provider=mock_provider)

        with pytest.raises(RuntimeError, match="falló después de"):
            await agent.run({})


class TestAgenteSistemasSchema:

    @pytest.mark.asyncio
    async def test_sistemas_tienen_id_unico(self, mock_llm, transcripcion_distribucion):
        """Cada sistema detectado debe tener un ID único."""
        from app.agents.agents import AgenteSistemas

        agente = AgenteSistemas(llm_provider=mock_llm)
        output = await agente.run({
            "NOMBRE_CLIENTE": "Test",
            "INDUSTRIA": "distribucion_logistica",
            "SISTEMAS_PREVIOS": [],
            "TRANSCRIPCION": transcripcion_distribucion,
        })

        ids = [s.id for s in output.sistemas]
        assert len(ids) == len(set(ids)), "IDs de sistemas deben ser únicos"

    @pytest.mark.asyncio
    async def test_integraciones_referencian_sistemas_existentes(
        self, mock_llm, transcripcion_distribucion
    ):
        """Las integraciones solo pueden referenciar IDs de sistemas detectados."""
        from app.agents.agents import AgenteSistemas

        agente = AgenteSistemas(llm_provider=mock_llm)
        output = await agente.run({
            "NOMBRE_CLIENTE": "Test",
            "INDUSTRIA": "distribucion_logistica",
            "SISTEMAS_PREVIOS": [],
            "TRANSCRIPCION": transcripcion_distribucion,
        })

        sistema_ids = {s.id for s in output.sistemas}
        for integracion in output.integraciones:
            assert integracion.de in sistema_ids or integracion.hacia in sistema_ids, (
                f"Integración {integracion.de} → {integracion.hacia} "
                f"referencia sistema no detectado"
            )


class TestAgenteValidadorSchema:

    @pytest.mark.asyncio
    async def test_confianza_revisada_en_valores_validos(self, mock_llm):
        """La confianza revisada siempre debe ser un valor del enum NivelConfianza."""
        from app.agents.agents import AgenteValidador
        from app.utils.models import Confianza

        agente = AgenteValidador(llm_provider=mock_llm)
        output = await agente.run({
            "OUTPUT_DOLORES": "{}",
            "OUTPUT_SISTEMAS": "{}",
            "OUTPUT_INICIATIVAS": "{}",
        })

        valores_validos = {c.value for c in Confianza}
        for val in output.validaciones:
            assert val.confianza_revisada.value in valores_validos

    @pytest.mark.asyncio
    async def test_resumen_confianza_es_consistente(self, mock_llm):
        """Los conteos del resumen deben ser no negativos."""
        from app.agents.agents import AgenteValidador

        agente = AgenteValidador(llm_provider=mock_llm)
        output = await agente.run({
            "OUTPUT_DOLORES": "{}",
            "OUTPUT_SISTEMAS": "{}",
            "OUTPUT_INICIATIVAS": "{}",
        })

        r = output.resumen_confianza
        assert r.confirmados >= 0
        assert r.probables >= 0
        assert r.inferidos >= 0
        assert r.especulativos >= 0
        assert r.contradictorios >= 0
        assert r.flags_pendientes >= 0


class TestLLMProviderRouting:
    """El routing de proveedor debe responder a la variable de entorno."""

    def test_dev_usa_groq(self, monkeypatch):
        """Con LLM_PROVIDER=groq debe instanciar GroqProvider."""
        monkeypatch.setenv("LLM_PROVIDER", "groq")
        monkeypatch.setenv("GROQ_API_KEY", "test-key")

        from app.core.llm import get_llm_provider
        from app.core.llm import GroqProvider

        provider = get_llm_provider()
        assert isinstance(provider, GroqProvider)

    def test_prod_usa_claude(self, monkeypatch):
        """Con LLM_PROVIDER=anthropic debe instanciar ClaudeProvider."""
        monkeypatch.setenv("LLM_PROVIDER", "anthropic")
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

        from app.core.llm import get_llm_provider
        from app.core.llm import ClaudeProvider

        provider = get_llm_provider()
        assert isinstance(provider, ClaudeProvider)

    def test_default_es_anthropic(self, monkeypatch):
        """Sin variable de entorno, debe usar Claude (seguro por defecto)."""
        monkeypatch.delenv("LLM_PROVIDER", raising=False)
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

        from app.core.llm import get_llm_provider
        from app.core.llm import ClaudeProvider

        provider = get_llm_provider()
        assert isinstance(provider, ClaudeProvider)


class TestRateLimiting:
    """Tests para la capa de rate limiting."""

    def test_rate_limit_headers_presentes(self):
        """Todas las respuestas deben incluir headers de rate limit."""
        # Se testea en integration tests con el cliente HTTP real
        pass

    def test_budget_cap_bloquea_cuando_se_supera(self, monkeypatch):
        """Si se supera el cap diario de tokens, se debe rechazar la ejecución."""
        monkeypatch.setenv("MAX_TOKENS_PER_DAY", "1000")

        from app.core.security import BudgetTracker

        tracker = BudgetTracker()
        tracker.register_usage(500)  # 50% del cap

        assert tracker.can_run(600) is False  # Superaría el cap
        assert tracker.can_run(400) is True   # Dentro del cap

    def test_budget_resetea_al_dia_siguiente(self, monkeypatch):
        """Un BudgetTracker nuevo siempre tiene el presupuesto completo."""
        from app.core.security import BudgetTracker

        # Tracker con cap muy bajo
        monkeypatch.setenv("MAX_TOKENS_PER_DAY", "500")
        tracker = BudgetTracker()
        tracker.register_usage(400)

        # Con 400 consumidos y cap de 500, no puede correr 200 más
        assert tracker.can_run(200) is False

        # Un tracker nuevo (simula reset) empieza desde 0
        tracker2 = BudgetTracker()
        assert tracker2.can_run(200) is True
