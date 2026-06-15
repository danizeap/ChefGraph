# Instrucciones de Claude Code — ChefGraph

Lee `AGENTS.md` para las reglas operativas completas de SDD+ (Drydock). Este archivo solo cubre
lo especifico de ChefGraph. Si entran en conflicto, `AGENTS.md` manda.

## Que es ChefGraph

Agente conversacional de cocina construido con LangGraph. Mantiene un JSON vivo, mutable y
versionado desde la intencion del usuario hasta el cierre del plato. Las especificaciones vivas
estan en `sdd-plus/specs/capabilities/`; el cambio activo en `sdd-plus/changes/chefgraph-mvp/`.

## Comandos

- `python scripts/sdd.py status` / `python scripts/sdd.py verify chefgraph-mvp` (en Windows usa `python`).
- `python app.py --scenario caso1` — demo guionizada (`--mock` para correr sin clave).
- `python -m pytest -q` — tests (corren en `mock`, sin clave).

## Reglas

- Nunca commitear `.env` ni claves (el hook de secretos de `.claude/hooks/` lo bloquea).
- Las especificaciones son la fuente de verdad; el codigo las implementa.
- Configura la clave en `.env` (ver `README.md`) para el LLM real; sin clave corre en `mock`.
- Trata auth, datos sensibles, migraciones y despliegue como alto impacto (requieren aprobacion).
