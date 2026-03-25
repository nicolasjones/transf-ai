"""
app/repositories/transcription_repository.py
"""

from sqlalchemy.orm import Session
from app.models.db import TranscripcionDB
from app.core.security import encrypt_sensitive, decrypt_sensitive


class TranscriptionRepository:

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        proyecto_id: str,
        contenido: str,
        area: str | None = None,
        fecha_reunion: str | None = None,
        participantes: list[str] | None = None,
    ) -> TranscripcionDB:
        word_count = len(contenido.split())
        t = TranscripcionDB(
            proyecto_id=proyecto_id,
            contenido_encriptado=encrypt_sensitive(contenido),
            area=area,
            fecha_reunion=fecha_reunion,
            word_count=word_count,
        )
        t.participantes = participantes or []
        self.db.add(t)
        self.db.commit()
        self.db.refresh(t)
        return t

    def list_by_project(self, proyecto_id: str) -> list[TranscripcionDB]:
        return (
            self.db.query(TranscripcionDB)
            .filter(TranscripcionDB.proyecto_id == proyecto_id)
            .order_by(TranscripcionDB.created_at.desc())
            .all()
        )

    def get_content(self, transcripcion_id: str) -> str | None:
        t = self.db.query(TranscripcionDB).filter(
            TranscripcionDB.id == transcripcion_id
        ).first()
        if not t:
            return None
        return decrypt_sensitive(t.contenido_encriptado)

    def mark_indexed(self, transcripcion_id: str) -> None:
        t = self.db.query(TranscripcionDB).filter(
            TranscripcionDB.id == transcripcion_id
        ).first()
        if t:
            t.embeddings_indexados = True
            self.db.commit()
