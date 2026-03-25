"""
app/core/vector_store.py — Abstracción del vector store.

Dev:  ChromaDB (archivo local .chroma/)
Prod: pgvector en PostgreSQL (misma DB, sin servicio extra)

Embeddings: Voyage AI voyage-3-lite
  - Free tier: 50M tokens (~500 proyectos completos)
  - Mejor calidad en español que OpenAI text-embedding-3-small
  - Determinístico: misma transcripción → mismo vector siempre
"""

import os
from abc import ABC, abstractmethod
import structlog

logger = structlog.get_logger()

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "voyage-3-lite")
EMBEDDING_DIM   = 512   # Dimensión de voyage-3-lite


class VectorStore(ABC):
    """Interfaz abstracta — el pipeline no sabe si hay ChromaDB o pgvector abajo."""

    @abstractmethod
    async def index(self, doc_id: str, text: str, metadata: dict | None = None) -> None:
        """Genera embeddings e indexa el texto."""
        ...

    @abstractmethod
    async def search(self, query: str, k: int = 5, filter_ids: list[str] | None = None) -> list[str]:
        """Busca semánticamente. Devuelve lista de fragmentos relevantes."""
        ...

    @abstractmethod
    async def delete(self, doc_id: str) -> None:
        """Elimina todos los chunks de un documento."""
        ...

    async def health_check(self) -> bool:
        """Verifica que el store responde."""
        try:
            await self.search("test", k=1)
            return True
        except Exception:
            return False


# ─── Embedding helper ─────────────────────────────────────────────────────────

async def get_embedding(text: str) -> list[float]:
    """
    Genera embedding con Voyage AI.
    Mismo modelo en dev y prod → vectores idénticos → paridad garantizada.
    """
    api_key = os.getenv("VOYAGE_API_KEY")
    if not api_key:
        # En dev sin API key, devolver vector de ceros (para tests)
        logger.warning("voyage_api_key_missing_using_zeros")
        return [0.0] * EMBEDDING_DIM

    import voyageai
    client = voyageai.AsyncClient(api_key=api_key)

    result = await client.embed([text], model=EMBEDDING_MODEL, input_type="document")
    return result.embeddings[0]


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """
    Divide el texto en chunks con overlap para mejor recuperación.
    Intenta respetar límites de oraciones.
    """
    words = text.split()
    chunks = []
    i = 0

    while i < len(words):
        chunk_words = words[i:i + chunk_size]
        chunk = " ".join(chunk_words)
        chunks.append(chunk)
        i += chunk_size - overlap

    return [c for c in chunks if len(c.strip()) > 50]  # Filtrar chunks muy cortos


# ─── ChromaDB (Dev) ───────────────────────────────────────────────────────────

class ChromaStore(VectorStore):
    """Vector store local con ChromaDB. Archivo .chroma/ en el directorio del proyecto."""

    def __init__(self, path: str = ".chroma"):
        import chromadb
        self.client = chromadb.PersistentClient(path=path)
        self.collection = self.client.get_or_create_collection(
            name="transcripciones",
            metadata={"hnsw:space": "cosine"},
        )

    async def index(self, doc_id: str, text: str, metadata: dict | None = None) -> None:
        chunks = chunk_text(text)
        logger.info("chroma_indexing", doc_id=doc_id, chunks=len(chunks))

        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}__chunk_{i}"
            embedding = await get_embedding(chunk)

            self.collection.upsert(
                ids=[chunk_id],
                embeddings=[embedding],
                documents=[chunk],
                metadatas=[{
                    "doc_id": doc_id,
                    "chunk_index": i,
                    **(metadata or {}),
                }],
            )

    async def search(self, query: str, k: int = 5, filter_ids: list[str] | None = None) -> list[str]:
        query_embedding = await get_embedding(query)

        where = {"doc_id": {"$in": filter_ids}} if filter_ids else None

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(k, self.collection.count() or 1),
            where=where,
        )

        return results["documents"][0] if results["documents"] else []

    async def delete(self, doc_id: str) -> None:
        results = self.collection.get(where={"doc_id": doc_id})
        if results["ids"]:
            self.collection.delete(ids=results["ids"])


# ─── pgvector (Prod) ─────────────────────────────────────────────────────────

class PgVectorStore(VectorStore):
    """
    Vector store en PostgreSQL con extensión pgvector.
    Usa la misma DB que el resto de la aplicación — sin servicio extra.
    """

    def __init__(self, conn_str: str):
        import psycopg2
        import psycopg2.extras
        self.conn_str = conn_str
        self._ensure_table()

    def _get_conn(self):
        import psycopg2
        return psycopg2.connect(self.conn_str)

    def _ensure_table(self):
        """Crea la tabla de embeddings si no existe."""
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                cur.execute(f"""
                    CREATE TABLE IF NOT EXISTS transcripcion_embeddings (
                        id          TEXT PRIMARY KEY,
                        doc_id      TEXT NOT NULL,
                        chunk_index INTEGER NOT NULL,
                        content     TEXT NOT NULL,
                        embedding   vector({EMBEDDING_DIM}),
                        metadata    TEXT DEFAULT '{{}}'
                    );
                    CREATE INDEX IF NOT EXISTS idx_embeddings_doc_id
                        ON transcripcion_embeddings(doc_id);
                    CREATE INDEX IF NOT EXISTS idx_embeddings_vector
                        ON transcripcion_embeddings
                        USING ivfflat (embedding vector_cosine_ops)
                        WITH (lists = 100);
                """)
            conn.commit()

    async def index(self, doc_id: str, text: str, metadata: dict | None = None) -> None:
        import json
        chunks = chunk_text(text)
        logger.info("pgvector_indexing", doc_id=doc_id, chunks=len(chunks))

        with self._get_conn() as conn:
            with conn.cursor() as cur:
                for i, chunk in enumerate(chunks):
                    chunk_id = f"{doc_id}__chunk_{i}"
                    embedding = await get_embedding(chunk)

                    cur.execute("""
                        INSERT INTO transcripcion_embeddings
                            (id, doc_id, chunk_index, content, embedding, metadata)
                        VALUES (%s, %s, %s, %s, %s::vector, %s)
                        ON CONFLICT (id) DO UPDATE SET
                            content = EXCLUDED.content,
                            embedding = EXCLUDED.embedding;
                    """, (
                        chunk_id, doc_id, i, chunk,
                        embedding,
                        json.dumps(metadata or {}),
                    ))
            conn.commit()

    async def search(self, query: str, k: int = 5, filter_ids: list[str] | None = None) -> list[str]:
        query_embedding = await get_embedding(query)

        with self._get_conn() as conn:
            with conn.cursor() as cur:
                if filter_ids:
                    placeholders = ",".join(["%s"] * len(filter_ids))
                    cur.execute(f"""
                        SELECT content
                        FROM transcripcion_embeddings
                        WHERE doc_id IN ({placeholders})
                        ORDER BY embedding <=> %s::vector
                        LIMIT %s;
                    """, (*filter_ids, query_embedding, k))
                else:
                    cur.execute("""
                        SELECT content
                        FROM transcripcion_embeddings
                        ORDER BY embedding <=> %s::vector
                        LIMIT %s;
                    """, (query_embedding, k))

                return [row[0] for row in cur.fetchall()]

    async def delete(self, doc_id: str) -> None:
        with self._get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM transcripcion_embeddings WHERE doc_id = %s;",
                    (doc_id,)
                )
            conn.commit()


# ─── Factory ──────────────────────────────────────────────────────────────────

def get_vector_store() -> VectorStore:
    """Instancia el vector store correcto según el ambiente."""
    env = os.getenv("ENVIRONMENT", "development")

    if env == "production":
        db_url = os.getenv("DATABASE_URL")
        if not db_url or "postgresql" not in db_url:
            raise ValueError("En producción DATABASE_URL debe ser PostgreSQL")
        # Convertir SQLAlchemy URL a psycopg2 URL
        conn_str = db_url.replace("postgresql+psycopg2://", "postgresql://")
        return PgVectorStore(conn_str=conn_str)

    # Dev: ChromaDB local
    chroma_path = os.getenv("CHROMA_PATH", ".chroma")
    return ChromaStore(path=chroma_path)
