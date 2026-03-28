"""
app/services/auth_service.py — Login, registro, Google OAuth, JWT.
"""

import os
from datetime import datetime, timedelta, timezone
from jose import jwt
import bcrypt
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.db import UserDB

SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
ALGORITHM  = "HS256"
EXPIRE_MIN = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:
        return False


class AuthService:

    def __init__(self, db: Session):
        self.db = db

    def create_token(self, user_id: str) -> str:
        expire = datetime.now(timezone.utc) + timedelta(minutes=EXPIRE_MIN)
        print(f"DEBUG CREATE_TOKEN: Firmando para {user_id} con SECRET_KEY='{SECRET_KEY[:5]}...'")
        return jwt.encode(
            {"sub": user_id, "exp": expire},
            SECRET_KEY, algorithm=ALGORITHM
        )

    def register(self, email: str, password: str, name: str) -> UserDB:
        if self.db.query(UserDB).filter(UserDB.email == email).first():
            raise HTTPException(status_code=409, detail={
                "code": "EMAIL_TAKEN",
                "message": "Ya existe una cuenta con ese email."
            })
        user = UserDB(
            email=email,
            name=name,
            hashed_password=get_password_hash(password),
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def login(self, email: str, password: str) -> UserDB:
        user = self.db.query(UserDB).filter(
            UserDB.email == email, UserDB.is_active == True
        ).first()
        if not user or not user.hashed_password:
            raise HTTPException(status_code=401, detail={
                "code": "INVALID_CREDENTIALS",
                "message": "Email o contraseña incorrectos."
            })
        if not verify_password(password, user.hashed_password):
            raise HTTPException(status_code=401, detail={
                "code": "INVALID_CREDENTIALS",
                "message": "Email o contraseña incorrectos."
            })
        return user

    def google_login(self, id_token: str) -> UserDB:
        from google.oauth2 import id_token as google_id_token
        from google.auth.transport import requests as google_requests

        client_id = os.getenv("GOOGLE_CLIENT_ID")
        try:
            idinfo = google_id_token.verify_oauth2_token(
                id_token, google_requests.Request(), client_id
            )
        except ValueError as e:
            raise HTTPException(status_code=401, detail={
                "code": "INVALID_GOOGLE_TOKEN",
                "message": "Token de Google inválido."
            })

        google_id = idinfo["sub"]
        email     = idinfo["email"]
        name      = idinfo.get("name", email.split("@")[0])
        avatar    = idinfo.get("picture")

        # Buscar por google_id o email
        user = (
            self.db.query(UserDB)
            .filter((UserDB.google_id == google_id) | (UserDB.email == email))
            .first()
        )

        if user:
            # Actualizar datos de Google si cambiaron
            user.google_id  = google_id
            user.avatar_url = avatar
            self.db.commit()
        else:
            user = UserDB(
                email=email, name=name,
                google_id=google_id, avatar_url=avatar,
            )
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)

        return user
