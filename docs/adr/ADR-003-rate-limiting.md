# ADR-003: Rate limiting para prevenir costos descontrolados

**Fecha:** 2026-03-25  
**Estado:** Aceptado  
**Prioridad:** CRÍTICA — protección financiera

## Contexto

Cada ejecución del pipeline consume tokens LLM (~$0.50/run en prod). Un bug, un loop 
infinito, o un ataque puede generar miles de llamadas y una factura inesperada enorme. 
Necesitamos protección en múltiples capas.

## Decisión: Rate limiting en 4 capas

### Capa 1 — Por endpoint en FastAPI (slowapi)
Límites por usuario autenticado, no por IP (más robusto):

| Endpoint | Límite | Razón |
|---|---|---|
| POST /projects/{id}/run | 5/hora por proyecto | Cada run = ~$0.50 en tokens |
| POST /transcriptions | 10/hora | Indexado consume embeddings |
| POST /questions/generate | 10/hora | Consume tokens LLM |
| POST /chat | 30/hora | Búsqueda vectorial, bajo costo |
| POST /export | 20/hora | CPU intensivo |
| POST /auth/login | 10/minuto | Protección brute force |

### Capa 2 — Circuit breaker por agente (tenacity)
Si un agente falla 3 veces consecutivas, el circuit breaker abre y detiene el pipeline.
Previene loops infinitos de retry que consumen tokens infinitos.

### Capa 3 — Budget cap global (variable de entorno)
`MAX_TOKENS_PER_DAY=500000` — si se supera, el pipeline rechaza nuevas ejecuciones 
hasta el día siguiente. Equivale a ~$1.50/día máximo en Claude API.

### Capa 4 — Alertas de gasto (Grafana)
Alerta si los tokens consumidos en 1 hora superan el promedio de 3 desviaciones estándar.

## Headers de rate limit en responses

Todos los endpoints incluyen:
```
X-RateLimit-Limit: 5
X-RateLimit-Remaining: 4  
X-RateLimit-Reset: 1711364400
Retry-After: 3547  (solo cuando es 429)
```

## Consecuencias

**Positivas:**
- Costo máximo acotado y predecible
- Protección ante bugs de producción
- Feedback claro al cliente (headers + mensaje de error)

**Negativas:**
- Puede interrumpir sesiones legítimas de trabajo intensivo
- Mitigación: los límites son generosos para uso normal (1 usuario, ~5 proyectos/día)
