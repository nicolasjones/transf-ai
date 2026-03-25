# ADR-001: Estrategia multi-proveedor de LLM

**Fecha:** 2026-03-25  
**Estado:** Aceptado  
**Autores:** Diego (Consultor / Product Owner)

## Contexto

El pipeline de 11 agentes hace llamadas frecuentes a modelos LLM. Durante el desarrollo, 
cada iteración de prompts cuesta dinero real si se usa Claude API. Necesitamos poder 
desarrollar y testear sin incurrir en costos, pero garantizar que en producción se use 
el modelo de mayor calidad para los outputs que llegan al cliente.

## Decisión

Implementar una interfaz abstracta `LLMProvider` con dos implementaciones concretas:

- **GroqProvider** (Llama 3.3 70B): desarrollo y CI — $0, sin tarjeta
- **ClaudeProvider** (claude-sonnet-4): producción — ~$0.50/proyecto completo

La selección se controla con la variable de entorno `LLM_PROVIDER`.

Los agentes más mecánicos (Validador, Gaps, Artefactos) pueden usar Groq incluso 
en producción para reducir costos un 40-60%, ya que su tarea es estructurar datos 
existentes, no razonar creativamente.

## Consecuencias

**Positivas:**
- Desarrollo completamente gratuito
- Tests en CI sin costo
- Fácil agregar nuevos proveedores (DeepSeek, Gemini) sin tocar la lógica

**Negativas / Riesgos:**
- Los outputs de Groq y Claude son cualitativamente distintos
- Mitigación: antes de deployar prompts a prod, validarlos contra Claude manualmente

## Alternativas descartadas

- **Solo Claude en todos los ambientes**: costo de desarrollo innecesario, $5-20/mes 
  solo en iteración de prompts
- **Ollama local**: calidad insuficiente para español técnico en modelos que corren 
  en CPU sin GPU dedicada
