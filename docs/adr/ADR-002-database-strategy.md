# ADR-002: Estrategia de base de datos y vector store

**Fecha:** 2026-03-25  
**Estado:** Aceptado

## Contexto

Necesitamos persistir proyectos, transcripciones y outputs de agentes (datos 
relacionales), más indexar transcripciones para búsqueda semántica RAG (datos vectoriales). 
Queremos paridad dev/prod sin servicios externos durante el desarrollo.

## Decisión

**Relacionales:**
- Dev: SQLite (archivo local, cero setup)
- Prod: PostgreSQL en el VPS (mismo servidor, cero costo adicional)
- ORM: SQLAlchemy — mismo código en ambos ambientes

**Vectoriales:**
- Dev: ChromaDB (archivo .chroma/, cero setup)
- Prod: pgvector extension en PostgreSQL (evita servicio separado)
- Embeddings: Voyage AI `voyage-3-lite` — free tier 50M tokens, mejor en español

**Regla crítica:** No usar tipos específicos de PostgreSQL (JSONB, UUID nativo, arrays) 
en el schema. Todo JSON se guarda como String. Esto garantiza portabilidad SQLite ↔ PostgreSQL.

**Migraciones:** Alembic gestiona la evolución del schema. Cada cambio = un archivo 
de migración versionado en el repo. El deploy corre `alembic upgrade head` automáticamente.

## Consecuencias

**Positivas:**
- Dev completamente offline y sin dependencias externas
- Un solo servicio en prod (PostgreSQL sirve tanto relacionales como vectores)
- Sin costo de servicios externos (Supabase, Pinecone, etc.)

**Negativas / Riesgos:**
- pgvector es menos performante que Pinecone a escala de miles de proyectos
- Mitigación: para el volumen actual (decenas de proyectos) es más que suficiente. 
  Migrar a Pinecone si se supera 10k proyectos.
- SQLite no soporta operaciones concurrentes de escritura — aceptable en dev (usuario único)
