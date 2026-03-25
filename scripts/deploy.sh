#!/bin/bash
# scripts/deploy.sh — Ejecutado por GitHub Actions en cada push a main
set -euo pipefail

APP_DIR="/var/www/transf-ai"
cd "$APP_DIR"

echo "[$(date)] Deploy iniciado"

# 1. Pull
git pull origin main

# 2. Backend — migraciones + dependencias
source backend/venv/bin/activate
pip install -r backend/requirements.txt --quiet
alembic -c backend/alembic.ini upgrade head
deactivate
echo "✓ Backend actualizado"

# 3. Frontend — build
cd frontend
npm ci --quiet
npm run build
cd ..
echo "✓ Frontend compilado"

# 4. Reiniciar servicios
sudo systemctl restart transf-ai-api
sudo systemctl restart transf-ai-worker
sudo systemctl restart transf-ai-frontend

# 5. Health check
sleep 5
curl -sf http://localhost:8000/api/v1/health > /dev/null || (echo "API no responde" && exit 1)
echo "✓ Health check OK"
echo "[$(date)] Deploy exitoso"
