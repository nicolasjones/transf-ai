#!/bin/bash
# scripts/setup_vps.sh — Setup inicial del VPS (correr una sola vez)
# Ubuntu 24.04 LTS en Hostinger
# Uso: ssh user@tu-vps 'bash -s' < scripts/setup_vps.sh

set -euo pipefail
echo "=== Transf-AI VPS Setup ==="

# ─── Sistema ──────────────────────────────────────────────────────────────────
apt-get update -qq
apt-get install -y -qq nginx certbot python3-certbot-nginx \
  python3.12 python3.12-venv python3-pip \
  postgresql postgresql-contrib redis-server \
  nodejs npm git curl build-essential

# ─── PostgreSQL ───────────────────────────────────────────────────────────────
sudo -u postgres psql << 'SQL'
CREATE USER transf_ai_user WITH PASSWORD 'CAMBIAR_ESTA_PASSWORD';
CREATE DATABASE transf_ai OWNER transf_ai_user;
GRANT ALL PRIVILEGES ON DATABASE transf_ai TO transf_ai_user;
SQL

# Habilitar pgvector
sudo -u postgres psql transf_ai -c "CREATE EXTENSION IF NOT EXISTS vector;"

# ─── Redis ────────────────────────────────────────────────────────────────────
systemctl enable redis-server
systemctl start redis-server

# ─── Directorio del proyecto ──────────────────────────────────────────────────
mkdir -p /var/www/transf-ai
cd /var/www/transf-ai
git clone https://github.com/TU_USUARIO/transf-ai.git .

# ─── Backend Python ───────────────────────────────────────────────────────────
cd backend
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt --quiet

# Crear .env desde el ejemplo
if [ ! -f /var/www/transf-ai/.env ]; then
  cp /var/www/transf-ai/.env.example /var/www/transf-ai/.env
  echo "⚠ IMPORTANTE: Editá /var/www/transf-ai/.env con tus API keys"
fi

# Correr migraciones
alembic upgrade head
echo "✓ Migraciones aplicadas"

# ─── Frontend Node ────────────────────────────────────────────────────────────
cd /var/www/transf-ai/frontend
npm install --quiet
npm run build
echo "✓ Frontend compilado"

# ─── Systemd services ─────────────────────────────────────────────────────────
# API FastAPI
cat > /etc/systemd/system/transf-ai-api.service << 'UNIT'
[Unit]
Description=Transf-AI FastAPI
After=network.target postgresql.service redis.service

[Service]
User=www-data
WorkingDirectory=/var/www/transf-ai/backend
EnvironmentFile=/var/www/transf-ai/.env
ExecStart=/var/www/transf-ai/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT

# Celery worker
cat > /etc/systemd/system/transf-ai-worker.service << 'UNIT'
[Unit]
Description=Transf-AI Celery Worker
After=network.target redis.service

[Service]
User=www-data
WorkingDirectory=/var/www/transf-ai/backend
EnvironmentFile=/var/www/transf-ai/.env
ExecStart=/var/www/transf-ai/backend/venv/bin/celery -A app.workers.pipeline_worker.celery_app worker --loglevel=info --concurrency=2
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
UNIT

# Frontend Next.js
cat > /etc/systemd/system/transf-ai-frontend.service << 'UNIT'
[Unit]
Description=Transf-AI Next.js Frontend
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/transf-ai/frontend
Environment=PORT=3000
Environment=NODE_ENV=production
ExecStart=/usr/bin/node server.js
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable transf-ai-api transf-ai-worker transf-ai-frontend
systemctl start  transf-ai-api transf-ai-worker transf-ai-frontend

# ─── Nginx ────────────────────────────────────────────────────────────────────
cat > /etc/nginx/sites-available/transf-ai << 'NGINX'
# Frontend
server {
    listen 80;
    server_name app.TU_DOMINIO.com;

    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}

# API + WebSocket
server {
    listen 80;
    server_name api.TU_DOMINIO.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # WebSocket
    location /ws/ {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 900s;
    }

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN";
    add_header X-Content-Type-Options "nosniff";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains";
}
NGINX

ln -sf /etc/nginx/sites-available/transf-ai /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx

# ─── SSL con certbot ──────────────────────────────────────────────────────────
# certbot --nginx -d app.TU_DOMINIO.com -d api.TU_DOMINIO.com --non-interactive --agree-tos -m TU_EMAIL
echo "⚠ Corré certbot manualmente después de apuntar los DNS:"
echo "  certbot --nginx -d app.TU_DOMINIO.com -d api.TU_DOMINIO.com"

# ─── Backup cron ──────────────────────────────────────────────────────────────
cp /var/www/transf-ai/scripts/backup_db.sh /etc/cron.daily/transf-ai-backup
chmod +x /etc/cron.daily/transf-ai-backup

echo ""
echo "=== Setup completado ==="
echo "Próximos pasos:"
echo "  1. Editá /var/www/transf-ai/.env con tus API keys"
echo "  2. Apuntá los DNS de app.TU_DOMINIO.com y api.TU_DOMINIO.com al VPS"
echo "  3. Corré certbot para SSL"
echo "  4. systemctl restart transf-ai-api transf-ai-worker transf-ai-frontend"
echo "  5. Verificá: curl https://api.TU_DOMINIO.com/api/v1/health"
