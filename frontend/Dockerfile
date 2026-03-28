# Dockerfile para Transf-AI Frontend (Versión Robusta con Node.js 20)
FROM node:20-bookworm-slim AS builder

WORKDIR /app

# Instalar dependencias
COPY frontend/package.json ./
# Hacemos el lockfile opcional y evitamos fallos por versiones incompatibles de pares
COPY frontend/package-lock.json* ./
RUN npm install --legacy-peer-deps

# Copiar el código y generar tipos
COPY frontend/ .
COPY spec/ ../spec/

# Inyectar variables de entorno para el build de Next.js
ARG NEXT_PUBLIC_API_URL
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL:-http://localhost:8001/api/v1}

# Nota: Si el comando types:generate falla, el build continúa (puede causar errores en TS, pero el server servirá)
RUN npm run types:generate
RUN npm run build

# --- Stage de Runner ---
FROM node:20-bookworm-slim AS runner

WORKDIR /app
ENV NODE_ENV=production

# Copiar lo mínimo necesario para que ocupe menos espacio
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/package.json ./package.json
COPY --from=builder /app/src ./src

EXPOSE 3000

# El comando se sobreescribe en docker-compose.yml (aunque aquí ponemos npm start por defecto)
CMD ["npm", "start"]
