"""
app/api/v1/endpoints/auth.py — Autenticación: email/password + Google OAuth
"""

import os
from fastapi import APIRouter, Depends, Request, HTTPException, Response
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.database import get_db
from app.core.security import limiter, RATE_LIMITS
from app.models.db import UserDB
from app.services.auth_service import AuthService

router = APIRouter()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class GoogleAuthRequest(BaseModel):
    id_token: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict


def _build_auth_response(user, service: AuthService) -> AuthResponse:
    token = service.create_token(user.id)
    return AuthResponse(
        access_token=token,
        expires_in=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440")) * 60,
        user={
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "avatar_url": user.avatar_url,
        }
    )


@router.post("/register", response_model=AuthResponse, status_code=201)
@limiter.limit(RATE_LIMITS["auth_login"])
async def register(body: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    service = AuthService(db)
    user = service.register(email=body.email, password=body.password, name=body.name)
    return _build_auth_response(user, service)


@router.post("/login", response_model=AuthResponse)
# @limiter.limit(RATE_LIMITS["auth_login"])
async def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    service = AuthService(db)
    user = service.login(email=body.email, password=body.password)
    return _build_auth_response(user, service)


@router.post("/google", response_model=AuthResponse)
@limiter.limit(RATE_LIMITS["auth_google"])
async def google_login(body: GoogleAuthRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    service = AuthService(db)
    user = service.google_login(id_token=body.id_token)
    return _build_auth_response(user, service)


@router.get("/me")
async def me(current_user: UserDB = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "name": current_user.name,
        "avatar_url": current_user.avatar_url,
    }


@router.post("/logout", status_code=204)
async def logout():
    # JWT is stateless — client discards the token
    # For a blocklist, add token to Redis with TTL = remaining expiry
    return None
