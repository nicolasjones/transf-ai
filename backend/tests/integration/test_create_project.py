import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.services.auth_service import AuthService
from app.models.db import UserDB
import uuid

@pytest.fixture
def mock_user(db_session):
    """Crea un usuario real en la base de datos de test."""
    user = UserDB(
        id=str(uuid.uuid4()),
        email="test_project@example.com",
        name="Test User",
        hashed_password="hashed_password_here"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user

@pytest.mark.asyncio
async def test_create_project_api(db_session, mock_user):
    """Verifica que el endpoint de creación de proyectos funcione."""
    from app.core.auth import get_current_user
    from app.core.database import get_db
    
    # Override dependencies
    app.dependency_overrides[get_current_user] = lambda: mock_user
    app.dependency_overrides[get_db] = lambda: db_session
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {
            "nombre_cliente": "Cliente Test S.A.",
            "industria": "manufactura",
            "objetivo": "Optimizar la cadena de suministro",
            "restricciones": ["Poco presupuesto"],
            "prioridades": ["Velocidad"],
            "areas_pendientes": ["Ventas", "Producción"]
        }
        response = await ac.post("/api/v1/projects", json=payload)
        
    # Limpiar overrides
    app.dependency_overrides.clear()
    
    assert response.status_code == 201
    data = response.json()
    assert data["nombre_cliente"] == "Cliente Test S.A."
    assert data["id"] is not None
    assert data["estado"] == "borrador"

@pytest.mark.asyncio
async def test_create_project_empty_fields(db_session, mock_user):
    """Prueba que falle si faltan campos requeridos."""
    from app.core.auth import get_current_user
    from app.core.database import get_db
    
    app.dependency_overrides[get_current_user] = lambda: mock_user
    app.dependency_overrides[get_db] = lambda: db_session
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {
            "nombre_cliente": "Cliente Test S.A."
            # Faltan industria y objetivo
        }
        response = await ac.post("/api/v1/projects", json=payload)
    
    app.dependency_overrides.clear()
    assert response.status_code == 422 # Validation Error
