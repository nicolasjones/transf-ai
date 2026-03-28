"""
Tests de integración — pipeline completo con DB en memoria y LLM mockeado.
Sin llamadas externas reales. Testean que las piezas se conectan correctamente.
"""

import pytest
import json

pytestmark = pytest.mark.integration


class TestPipelineIntegration:
    """Pipeline completo con mocks — verifica el encadenamiento de agentes."""

    @pytest.mark.asyncio
    async def test_pipeline_completo_produce_output_valido(
        self, mock_llm, transcripcion_distribucion, proyecto_data
    ):
        """El pipeline de principio a fin debe producir un DiagnosticoCompleto válido."""
        from app.pipeline.pipeline import Pipeline
        from app.utils.models import ProyectoContexto

        proyecto = ProyectoContexto(**proyecto_data)
        pipeline = Pipeline(llm_provider=mock_llm)
        pipeline.setup(proyecto, transcripcion_distribucion)

        state = await pipeline.run_all()

        # Todos los agentes deben haber corrido sin error
        assert state.errores == [], f"Pipeline tuvo errores: {state.errores}"
        assert state.dolores is not None
        assert state.sistemas is not None
        assert state.stakeholders is not None
        assert state.iniciativas is not None
        assert state.gaps is not None
        assert state.validador is not None
        assert state.orquestador is not None

    @pytest.mark.asyncio
    async def test_agentes_paralelos_no_interfieren(
        self, mock_llm, transcripcion_distribucion, proyecto_data
    ):
        """Los 3 agentes de Fase 1 corren en paralelo sin condiciones de carrera."""
        import asyncio
        from app.pipeline.pipeline import Pipeline
        from app.utils.models import ProyectoContexto

        proyecto = ProyectoContexto(**proyecto_data)
        pipeline = Pipeline(llm_provider=mock_llm)
        pipeline.setup(proyecto, transcripcion_distribucion)

        # Correr el pipeline 3 veces concurrentemente
        tasks = [pipeline.run_all() for _ in range(3)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for r in results:
            assert not isinstance(r, Exception), f"Ejecución concurrent falló: {r}"

    @pytest.mark.asyncio
    async def test_pipeline_maneja_transcripcion_vacia(self, mock_llm, proyecto_data):
        """Una transcripción muy corta debe fallar gracefully, no con excepción."""
        from app.pipeline.pipeline import Pipeline
        from app.utils.models import ProyectoContexto

        proyecto = ProyectoContexto(**proyecto_data)
        pipeline = Pipeline(llm_provider=mock_llm)
        pipeline.setup(proyecto, "Transcripción muy corta.")

        state = await pipeline.run_all()
        # Debe completar (con o sin errores), nunca lanzar excepción
        assert state is not None

    @pytest.mark.asyncio
    async def test_tokens_se_registran_en_state(
        self, mock_llm, transcripcion_distribucion, proyecto_data
    ):
        """El pipeline debe registrar la cantidad de tokens consumidos."""
        from app.pipeline.pipeline import Pipeline
        from app.utils.models import ProyectoContexto

        proyecto = ProyectoContexto(**proyecto_data)
        pipeline = Pipeline(llm_provider=mock_llm)
        pipeline.setup(proyecto, transcripcion_distribucion)

        state = await pipeline.run_all()

        # tokens_consumidos debe ser un entero positivo
        assert hasattr(state, 'tokens_consumidos')
        assert state.tokens_consumidos >= 0


class TestRepositoryIntegration:
    """Repository con SQLite en memoria — verifica persistencia y queries."""

    def test_crear_y_recuperar_proyecto(self, db_session, proyecto_data):
        """Un proyecto guardado debe poder recuperarse por ID."""
        from app.repositories.project_repository import ProjectRepository

        repo = ProjectRepository(db_session)
        proyecto = repo.create(user_id="user-123", **proyecto_data)

        assert proyecto.id is not None
        recuperado = repo.get_by_id(proyecto.id, user_id="user-123")
        assert recuperado.nombre_cliente == proyecto_data["nombre_cliente"]

    def test_usuario_no_ve_proyectos_ajenos(self, db_session, proyecto_data):
        """Un usuario no debe poder ver proyectos de otro usuario."""
        from app.repositories.project_repository import ProjectRepository

        repo = ProjectRepository(db_session)
        proyecto = repo.create(user_id="user-A", **proyecto_data)

        # user-B intenta acceder al proyecto de user-A
        resultado = repo.get_by_id(proyecto.id, user_id="user-B")
        assert resultado is None

    def test_listar_proyectos_solo_del_usuario(self, db_session, proyecto_data):
        """list_by_user solo debe devolver proyectos del usuario solicitado."""
        from app.repositories.project_repository import ProjectRepository

        repo = ProjectRepository(db_session)
        # Crear proyectos de dos usuarios distintos
        repo.create(user_id="user-A", **proyecto_data)
        repo.create(user_id="user-A", **{**proyecto_data, "nombre_cliente": "Otro SA"})
        repo.create(user_id="user-B", **proyecto_data)

        proyectos_a, _ = repo.list_by_user(user_id="user-A")
        assert len(proyectos_a) == 2
        for p in proyectos_a:
            assert p.user_id == "user-A"

    def test_soft_delete_no_borra_de_la_db(self, db_session, proyecto_data):
        """Archivar un proyecto no lo borra — lo marca como archivado."""
        from app.repositories.project_repository import ProjectRepository
        from app.models.db import ProyectoEstadoDB

        repo = ProjectRepository(db_session)
        proyecto = repo.create(user_id="user-123", **proyecto_data)
        repo.archive(proyecto.id, user_id="user-123")

        # No aparece en el listado normal
        activos, _ = repo.list_by_user(user_id="user-123")
        assert proyecto.id not in [p.id for p in activos]

        # Pero existe en la DB con estado archivado
        raw = repo.get_by_id_admin(proyecto.id)
        assert raw is not None
        assert raw.estado == ProyectoEstadoDB.archivado


class TestVectorStoreIntegration:
    """VectorStore con ChromaDB — verifica indexado y búsqueda semántica."""

    @pytest.mark.asyncio
    async def test_indexar_y_buscar_transcripcion(self, tmp_path, transcripcion_distribucion):
        """Un fragmento indexado debe aparecer en búsquedas relevantes."""
        from app.core.vector_store import ChromaStore

        store = ChromaStore(path=str(tmp_path / "test_chroma"))
        await store.index("doc-001", transcripcion_distribucion)

        resultados = await store.search("stock en tiempo real", k=3)

        assert len(resultados) > 0
        # El resultado debe ser texto, no vacío
        assert all(len(r) > 0 for r in resultados)

    @pytest.mark.asyncio
    async def test_busqueda_semantica_encuentra_sinonimos(self, tmp_path):
        """La búsqueda semántica debe encontrar fragmentos con vocabulario similar."""
        from app.core.vector_store import ChromaStore

        store = ChromaStore(path=str(tmp_path / "test_chroma_2"))
        texto = "No podemos saber cuántas unidades tenemos disponibles en el almacén."
        await store.index("doc-002", texto)

        # Buscar con vocabulario diferente pero mismo concepto
        resultados = await store.search("visibilidad de inventario en depósito", k=3)

        assert len(resultados) > 0


class TestRateLimitIntegration:
    """Rate limiting en endpoints — verifica que los límites se aplican correctamente."""

    @pytest.mark.asyncio
    async def test_pipeline_bloqueado_despues_del_limite(self, async_client):
        """Después de N llamadas a Auth en una hora, debe devolver 429 y headers de rate limit."""
        resp_429 = None
        for _ in range(12):
            resp = await async_client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "abc"})
            if resp.status_code == 429:
                resp_429 = resp
                break
                
        assert resp_429 is not None
        assert "Retry-After" in resp_429.headers or "x-ratelimit-limit" in resp_429.headers


class TestOpenAPISpec:
    """Verifica que el spec OpenAPI está alineado con la implementación."""

    def test_spec_es_yaml_valido(self):
        """El archivo openapi.yaml debe ser YAML válido."""
        import yaml
        import os

        spec_path = os.path.join(
            os.path.dirname(__file__), "../../../spec/openapi.yaml"
        )

        with open(spec_path) as f:
            spec = yaml.safe_load(f)

        assert spec["openapi"].startswith("3.")
        assert "paths" in spec
        assert "components" in spec

    def test_todos_los_endpoints_tienen_rate_limit_documentado(self):
        """Endpoints que consumen LLM deben tener x-rate-limit en el spec."""
        import yaml
        import os

        spec_path = os.path.join(
            os.path.dirname(__file__), "../../../spec/openapi.yaml"
        )

        with open(spec_path) as f:
            spec = yaml.safe_load(f)

        endpoints_llm = ["/projects/{proyecto_id}/run", "/projects/{proyecto_id}/chat",
                         "/projects/{proyecto_id}/questions/generate"]

        for path in endpoints_llm:
            if path in spec["paths"]:
                for method, op in spec["paths"][path].items():
                    if isinstance(op, dict):
                        assert "x-rate-limit" in op, (
                            f"Endpoint {method.upper()} {path} consume LLM "
                            f"pero no tiene x-rate-limit en el spec"
                        )

    def test_todos_los_schemas_tienen_required(self):
        """Los schemas de request deben declarar sus campos requeridos."""
        import yaml
        import os

        spec_path = os.path.join(
            os.path.dirname(__file__), "../../../spec/openapi.yaml"
        )

        with open(spec_path) as f:
            spec = yaml.safe_load(f)

        schemas = spec["components"]["schemas"]
        request_schemas = [k for k in schemas if k.endswith("Request")]

        for schema_name in request_schemas:
            schema = schemas[schema_name]
            assert "required" in schema or schema.get("type") != "object", (
                f"Schema {schema_name} es un objeto de request sin campo 'required'"
            )
