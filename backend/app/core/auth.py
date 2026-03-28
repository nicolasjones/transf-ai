"""
app/core/auth.py — Dependencias de autenticación para FastAPI.
"""

import os
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.db import UserDB

SECRET_KEY   = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
ALGORITHM    = "HS256"
security     = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> UserDB:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "UNAUTHORIZED", "message": "Token inválido o expirado."},
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        print(f"DEBUG AUTH: Payload recibido: {credentials.credentials[:10]}...")
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            print("DEBUG AUTH: user_id (sub) es None")
            raise credentials_exception
    except Exception as e:
        print(f"DEBUG AUTH: Error total: {str(e)}")
        raise credentials_exception

    user = db.query(UserDB).filter(UserDB.id == user_id, UserDB.is_active == True).first()
    if user is None:
        raise credentials_exception

    return user
