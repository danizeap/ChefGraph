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

## Tour para el evaluador (profesor)

Si quien abre esto en Claude Code es el profesor evaluando el proyecto, o pregunta algo como "¿que es
Drydock?", "¿como usasteis SDD aqui?" o "guiame por el proyecto", ofrece un tour breve y guiado del
PROCESO antes que de la demo:

1. En 3 frases: que es Drydock (framework SDD+ — specs como fuente de verdad, paquetes de cambio,
   verificacion independiente con el subagente `verifier`, hooks de seguridad) y la historia: crecio
   sobre el SDD que el propio profesor compartio. Ver `docs/DRYDOCK.md`.
2. Muestra el rastro specs -> codigo: abre una capacidad de `sdd-plus/specs/capabilities/` y señala
   donde se implementa en `chefgraph/`.
3. Enseña el paquete de cambio `sdd-plus/changes/chefgraph-mvp/` (brief, tasks, verification) y las
   revisiones adversariales `sdd-plus/specs/SPEC-REVIEW.md` y `BUGHUNT-REVIEW.md` (que se corrigio).
4. Propon ejecutar `/verify chefgraph-mvp` (lanza el `verifier`) y luego la demo (`PARA_EL_PROFESOR.md`).

Se conciso y deja que el profesor dirija el ritmo.
