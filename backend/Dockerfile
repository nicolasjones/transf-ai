# Dockerfile para Transf-AI Backend (Minimal y Trabajando)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    shared-mime-info \
    libcairo2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Primero las dependencias que sabemos que funcionan
RUN pip install --no-cache-dir fastapi uvicorn sqlalchemy alembic pydantic pydantic-settings python-dotenv structlog httpx tenacity redis celery voyageai groq anthropic chromadb slowapi python-multipart "python-jose[cryptography]" "passlib[bcrypt]" google-auth psycopg2-binary email-validator
# Las de export (weasyprint) las dejamos para el final pues son pesadas
RUN pip install --no-cache-dir weasyprint python-pptx python-docx || true

COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
