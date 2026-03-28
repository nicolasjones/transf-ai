"""
app/repositories/project_repository.py
Data access layer for projects. All DB queries live here.
"""

from sqlalchemy.orm import Session
from app.models.db import ProyectoDB, ProyectoEstadoDB
from datetime import datetime, timezone


class ProjectRepository:

    def __init__(self, db: Session):
        self.db = db

    def create(self, user_id: str, **kwargs) -> ProyectoDB:
        proyecto = ProyectoDB(user_id=user_id)
        for key, value in kwargs.items():
            if hasattr(proyecto, key):
                setattr(proyecto, key, value)
        self.db.add(proyecto)
        self.db.commit()
        self.db.refresh(proyecto)
        return proyecto

    def get_by_id(self, proyecto_id: str, user_id: str) -> ProyectoDB | None:
        return (
            self.db.query(ProyectoDB)
            .filter(
                ProyectoDB.id == proyecto_id,
                ProyectoDB.user_id == user_id,
                ProyectoDB.estado != ProyectoEstadoDB.archivado,
            )
            .first()
        )

    def get_by_id_admin(self, proyecto_id: str) -> ProyectoDB | None:
        return self.db.query(ProyectoDB).filter(ProyectoDB.id == proyecto_id).first()

    def list_by_user(
        self,
        user_id: str,
        page: int = 1,
        page_size: int = 20,
        estado: str | None = None,
        industria: str | None = None,
    ) -> tuple[list[ProyectoDB], int]:
        query = self.db.query(ProyectoDB).filter(
            ProyectoDB.user_id == user_id,
            ProyectoDB.estado != ProyectoEstadoDB.archivado,
        )
        if estado:
            query = query.filter(ProyectoDB.estado == estado)
        if industria:
            query = query.filter(ProyectoDB.industria == industria)

        total = query.count()
        items = (
            query
            .order_by(ProyectoDB.updated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return items, total

    def update(self, proyecto_id: str, user_id: str, **kwargs) -> ProyectoDB | None:
        proyecto = self.get_by_id(proyecto_id, user_id)
        if not proyecto:
            return None
        for key, value in kwargs.items():
            if hasattr(proyecto, key) and key not in ("id", "user_id", "created_at"):
                setattr(proyecto, key, value)
        proyecto.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(proyecto)
        return proyecto

    def archive(self, proyecto_id: str, user_id: str) -> bool:
        proyecto = self.get_by_id(proyecto_id, user_id)
        if not proyecto:
            return False
        proyecto.estado = ProyectoEstadoDB.archivado
        proyecto.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        return True
