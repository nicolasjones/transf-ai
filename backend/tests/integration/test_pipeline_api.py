import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.models.db import UserDB, ProyectoDB, ProyectoEstadoDB, TranscripcionDB
from app.repositories.transcription_repository import TranscriptionRepository
import uuid
from unittest.mock import patch, MagicMock

@pytest.fixture
def mock_all(db_session):
    """Crea un usuario, proyecto y transcripción usando el repositorio."""
    user = UserDB(
        id=str(uuid.uuid4()),
        email="pipeline@example.com",
        name="Test User",
        hashed_password="hashed_password_here"
    )
    db_session.add(user)
    db_session.commit()
    
    project = ProyectoDB(
        id=str(uuid.uuid4()),
        user_id=user.id,
        nombre_cliente="Cliente Test S.A.",
        industria="manufactura",
        objetivo="Test",
        estado=ProyectoEstadoDB.borrador
    )
    db_session.add(project)
    db_session.commit()
    
    repo = TranscriptionRepository(db_session)
    trans = repo.create(
        proyecto_id=project.id,
        contenido="Esta es la transcripcion de la reunion de ventas. El objetivo de la reunion es analizar los procesos actuales y detectar cuellos de botella en la cadena de suministro, especialmente en lo que respecta a la visibilidad de stock en tiempo real para los vendedores.",
        area="Ventas",
        participantes=["Juan", "Pedro"]
    )
    
    return user, project, trans

@pytest.mark.asyncio
async def test_run_analysis_api(db_session, mock_all):
    """Verifica el endpoint de inicio de pipeline."""
    user, project, trans = mock_all
    from app.core.auth import get_current_user
    from app.core.database import get_db
    
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: db_session
    
    # Mock execute_pipeline
    with patch("app.api.v1.endpoints.pipeline.execute_pipeline") as mock_pipeline:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            payload = {
                "transcripcion_ids": [trans.id]
            }
            response = await ac.post(f"/api/v1/projects/{project.id}/run", json=payload)
            
    app.dependency_overrides.clear()
    
    assert response.status_code == 202
    data = response.json()
    assert data["job_id"] is not None
    assert data["proyecto_id"] == project.id
    assert data["estado"] == "encolado"
