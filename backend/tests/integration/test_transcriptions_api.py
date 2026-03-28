import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.models.db import UserDB, ProyectoDB, ProyectoEstadoDB
import uuid

@pytest.fixture
def mock_project(db_session):
    """Crea un usuario y un proyecto real en la base de datos de test."""
    user = UserDB(
        id=str(uuid.uuid4()),
        email="transc@example.com",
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
    db_session.refresh(project)
    return user, project

@pytest.mark.asyncio
async def test_upload_transcription_api(db_session, mock_project):
    """Verifica el endpoint de subida de transcripciones."""
    user, project = mock_project
    from app.core.auth import get_current_user
    from app.core.database import get_db
    
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: db_session
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {
            "contenido": "Esta es la transcripcion de la reunion de ventas. El objetivo de la reunion es analizar los procesos actuales y detectar cuellos de botella en la cadena de suministro, especialmente en lo que respecta a la visibilidad de stock en tiempo real para los vendedores.",
            "area": "Ventas",
            "fecha_reunion": "2026-03-25",
            "participantes": ["Juan", "Pedro"]
        }
        response = await ac.post(f"/api/v1/projects/{project.id}/transcriptions", json=payload)
        
    app.dependency_overrides.clear()
    
    assert response.status_code == 201
    data = response.json()
    assert data["word_count"] > 0
    assert data["proyecto_id"] == project.id
    
    # Verificar que se guardó en la DB
    from app.models.db import TranscripcionDB
    trans = db_session.query(TranscripcionDB).filter(TranscripcionDB.id == data["id"]).first()
    assert trans is not None
    assert trans.area == "Ventas"
