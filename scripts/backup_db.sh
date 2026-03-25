#!/bin/bash
# scripts/backup_db.sh
# Backup diario de PostgreSQL → Backblaze B2
# Instalar como: /etc/cron.daily/transf-ai-backup
#
# Prerequisitos:
#   apt install postgresql-client
#   pip install b2  (Backblaze B2 CLI)
#   b2 authorize-account <keyID> <applicationKey>
#
# Variables de entorno requeridas (en /etc/environment o el systemd unit):
#   DB_NAME, DB_USER, B2_BUCKET_NAME
#
# Costo estimado: ~$0.006/GB/mes en Backblaze B2
# Con 30 días de retención y DB de ~100MB: ~$0.02/mes

set -euo pipefail

# ─── Configuración ────────────────────────────────────────────────────────────
DB_NAME="${DB_NAME:-transf_ai}"
DB_USER="${DB_USER:-transf_ai_user}"
B2_BUCKET="${B2_BUCKET_NAME:-transf-ai-backups}"
RETENTION_DAYS=30
BACKUP_DIR="/tmp/transf_ai_backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="backup_${DATE}.sql.gz"
LOG_FILE="/var/log/transf_ai_backup.log"

# ─── Funciones ────────────────────────────────────────────────────────────────
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

error_exit() {
    log "ERROR: $1"
    # Aquí podrías agregar notificación por email si querés
    exit 1
}

# ─── Pre-checks ───────────────────────────────────────────────────────────────
mkdir -p "$BACKUP_DIR"
command -v pg_dump >/dev/null 2>&1 || error_exit "pg_dump no instalado"
command -v b2 >/dev/null 2>&1 || error_exit "Backblaze B2 CLI no instalado"

log "Iniciando backup de $DB_NAME"

# ─── Dump de la base de datos ─────────────────────────────────────────────────
BACKUP_PATH="$BACKUP_DIR/$BACKUP_FILE"

pg_dump \
    --username="$DB_USER" \
    --dbname="$DB_NAME" \
    --no-password \
    --format=plain \
    --clean \
    --if-exists \
    | gzip > "$BACKUP_PATH" \
    || error_exit "pg_dump falló"

BACKUP_SIZE=$(du -sh "$BACKUP_PATH" | cut -f1)
log "Backup generado: $BACKUP_FILE ($BACKUP_SIZE)"

# ─── Upload a Backblaze B2 ────────────────────────────────────────────────────
b2 upload-file \
    "$B2_BUCKET" \
    "$BACKUP_PATH" \
    "backups/$BACKUP_FILE" \
    || error_exit "Upload a B2 falló"

log "Backup subido a B2: $B2_BUCKET/backups/$BACKUP_FILE"

# ─── Limpiar archivo local ────────────────────────────────────────────────────
rm -f "$BACKUP_PATH"
log "Archivo local eliminado"

# ─── Eliminar backups viejos de B2 (retención de 30 días) ────────────────────
CUTOFF_DATE=$(date -d "$RETENTION_DAYS days ago" +%Y%m%d)

log "Eliminando backups anteriores a $CUTOFF_DATE..."
b2 ls --json "$B2_BUCKET" backups/ 2>/dev/null | \
    python3 -c "
import json, sys, subprocess
files = json.load(sys.stdin)
for f in files:
    name = f.get('fileName', '')
    date_part = name.split('_')[1] if '_' in name else ''
    if date_part and date_part < '$CUTOFF_DATE':
        print(f'Eliminando: {name}')
        subprocess.run(['b2', 'delete-file-version', f['fileId']], check=False)
" || log "Warning: No se pudieron limpiar backups viejos (no es crítico)"

log "Backup completado exitosamente"

# ─── Verificación opcional: test de restore en sandbox ───────────────────────
# Descomentar para verificar que el backup es restaurable (costoso en tiempo)
#
# if [ "${TEST_RESTORE:-false}" = "true" ]; then
#     TEST_DB="transf_ai_restore_test"
#     createdb "$TEST_DB" 2>/dev/null || true
#     b2 download-file-by-name "$B2_BUCKET" "backups/$BACKUP_FILE" \
#         /tmp/restore_test.sql.gz
#     gunzip < /tmp/restore_test.sql.gz | psql -U "$DB_USER" "$TEST_DB"
#     dropdb "$TEST_DB"
#     rm -f /tmp/restore_test.sql.gz
#     log "Test de restore exitoso"
# fi

exit 0
