# Transf-AI

Sistema de diagnóstico empresarial impulsado por IA.  
De transcripción de entrevistas a roadmap de transformación digital.

## Setup en 5 minutos (desarrollo)

### Prerequisitos
- Python 3.12+
- Node.js 20+
- Redis (para la cola de tareas)

### 1. Clonar y configurar
```bash
git clone https://github.com/tu-usuario/transf-ai.git
cd transf-ai

# Variables de entorno
cp .env.example .env.local
# Editar .env.local con tus API keys (Groq y Voyage AI)
```

### 2. Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt

# Crear tablas (dev — en prod usa Alembic)
python -c "from app.models.db import Base; from app.core.database import engine; Base.metadata.create_all(engine)"

# Arrancar API
uvicorn app.main:app --reload --port 8000
```

### 3. Celery worker (en otra terminal)
```bash
cd backend
source venv/bin/activate
celery -A app.workers.pipeline_worker.celery_app worker --loglevel=info
```

### 4. Frontend
```bash
cd frontend
npm install

# Generar tipos TypeScript desde el spec OpenAPI
npx openapi-typescript ../spec/openapi.yaml --output src/types/api.ts

npm run dev  # http://localhost:3000
```

### 5. Verificar que todo funciona
```bash
curl http://localhost:8000/api/v1/health
# → {"status": "ok", "database": "ok", "redis": "ok", "vector_store": "ok"}
```

## Correr tests
```bash
cd backend
pytest tests/unit/ tests/integration/ -v
# Coverage mínimo: 80% — falla si no se alcanza
```

## Validar el spec OpenAPI
```bash
pip install openapi-spec-validator
python -c "
from openapi_spec_validator import validate
import yaml
with open('spec/openapi.yaml') as f:
    validate(yaml.safe_load(f))
print('✓ Spec válido')
"
```

## Arquitectura

```
spec/
  openapi.yaml          ← Fuente de verdad de la API

backend/
  app/
    agents/             ← 11 agentes del pipeline
    api/v1/endpoints/   ← FastAPI endpoints (implementan el spec)
    core/               ← LLM provider, vector store, seguridad, DB
    models/             ← SQLAlchemy models (portables SQLite ↔ PostgreSQL)
    pipeline/           ← Orquestador del pipeline
    workers/            ← Celery tasks (pipeline async)
    utils/              ← Modelos Pydantic de los outputs
  tests/
    unit/               ← Tests de agentes y lógica de negocio
    integration/        ← Tests de pipeline completo y DB
    fixtures/           ← Transcripciones de ejemplo por industria

frontend/
  src/
    types/api.ts        ← Generado automáticamente desde openapi.yaml
    ...

docs/
  adr/                  ← Architecture Decision Records

scripts/
  backup_db.sh          ← Backup diario a Backblaze B2
```

## Variables de entorno clave

| Variable | Dev | Prod |
|---|---|---|
| `LLM_PROVIDER` | `groq` | `anthropic` |
| `DATABASE_URL` | `sqlite:///./dev.db` | `postgresql://...` |
| `ENVIRONMENT` | `development` | `production` |
| `MAX_TOKENS_PER_DAY` | `500000` | `500000` |

Ver `.env.example` para la lista completa.

## Deploy al VPS

```bash
# En el servidor (primera vez)
./scripts/setup_vps.sh

# Deploys siguientes (desde tu máquina)
git push origin main
# GitHub Actions hace el resto automáticamente
```

## Decisiones de arquitectura

Ver `docs/adr/` para el razonamiento detrás de las decisiones clave:
- [ADR-001](docs/adr/ADR-001-llm-provider-strategy.md): Por qué Groq en dev y Claude en prod
- [ADR-002](docs/adr/ADR-002-database-strategy.md): SQLite/ChromaDB en dev → PostgreSQL/pgvector en prod
- [ADR-003](docs/adr/ADR-003-rate-limiting.md): Estrategia de rate limiting para proteger costos
