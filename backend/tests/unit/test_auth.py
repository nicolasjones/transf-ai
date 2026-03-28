import pytest
from app.services.auth_service import AuthService, verify_password
from app.models.db import UserDB
from fastapi import HTTPException

def test_register_user_success(db_session):
    """Prueba el registro exitoso de un usuario."""
    service = AuthService(db_session)
    user = service.register("test@example.com", "SecurePass123!", "Test User")
    
    assert user.email == "test@example.com"
    assert user.name == "Test User"
    assert verify_password("SecurePass123!", user.hashed_password)

def test_register_duplicate_email(db_session):
    """Prueba que no se permita registrar el mismo email dos veces."""
    service = AuthService(db_session)
    service.register("dup@example.com", "pass1", "User 1")
    
    with pytest.raises(HTTPException) as excinfo:
        service.register("dup@example.com", "pass2", "User 2")
    
    assert excinfo.value.status_code == 409
    assert excinfo.value.detail["code"] == "EMAIL_TAKEN"

def test_authenticate_user_success(db_session):
    """Prueba el login exitoso."""
    password = "MySafePassword123"
    service = AuthService(db_session)
    service.register("auth@example.com", password, "Auth User")
    
    user = service.login("auth@example.com", password)
    assert user is not None
    assert user.email == "auth@example.com"

def test_authenticate_user_wrong_password(db_session):
    """Prueba que el login falle con contraseña incorrecta."""
    service = AuthService(db_session)
    service.register("wrong@example.com", "right_pass", "User")
    
    with pytest.raises(HTTPException) as excinfo:
        service.login("wrong@example.com", "wrong_pass")
    assert excinfo.value.status_code == 401

def test_authenticate_user_not_found(db_session):
    """Prueba que el login falle si el usuario no existe."""
    service = AuthService(db_session)
    with pytest.raises(HTTPException) as excinfo:
        service.login("nonexistent@example.com", "any_pass")
    assert excinfo.value.status_code == 401
