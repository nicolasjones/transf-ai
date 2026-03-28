"""
app/core/database.py — Configuración de la base de datos.
Soporta SQLite (dev) y PostgreSQL (prod) con el mismo código.
"""

import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./transf_ai_dev.db")

# SQLite necesita check_same_thread=False para FastAPI (async)
connect_args = {"check_same_thread": False} if "sqlite" in DATABASE_URL else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """Dependency injection para FastAPI — una sesión por request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def check_db_health() -> bool:
    """Verifica que la DB responde — usado en el health check."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
