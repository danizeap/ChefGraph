# Construido con Drydock — Desarrollo Dirigido por Especificaciones

## La historia en breve

Compartiste con nosotros tu enfoque de **SDD (Desarrollo Dirigido por Especificaciones)**. Lo tomamos y lo hicimos crecer
hasta convertirlo en **Drydock**, un framework SDD+ y plugin de Claude Code que transforma «las especificaciones antes que el código»
en un ciclo de vida exigido y auditable. **ChefGraph es el primer proyecto real que construimos
de principio a fin con Drydock**, así que esta entrega es dos cosas a la vez: un agente de cocina
funcional en LangGraph y una demostración en vivo de las herramientas que tu propio SDD inspiró.

## Lo que Drydock añade sobre el SDD básico

- **Especificaciones vivas de capacidades** (`sdd-plus/specs/capabilities/*.md`): la fuente de verdad,
  escritas como requisitos verificables con `SHALL` y escenarios `WHEN/THEN`. El código es un
  artefacto de implementación *de las especificaciones*, y no al revés.
- **Paquetes de cambio** (`sdd-plus/changes/<name>/`): cada cambio significativo lleva un
  archivo `brief`, `plan`, `tasks`, `decision-log` y `verification`, además de *especificaciones delta*.
- **Estándares** (`sdd-plus/standards/`): estándares de ingeniería, de seguridad/despliegue, de documentación y
  de uso eficiente de tokens a los que se somete el trabajo.
- **Verificación independiente**: quien implementa informa; un agente `verifier` separado revisa
  el diff, ejecuta las pruebas y valida la evidencia antes de dar nada por terminado.
- **Salvaguardas estrictas (hooks)**: por ejemplo, una protección de secretos que *impide que los agentes escriban
  archivos `.env` o de credenciales*. (Notarás que no hay ningún `.env.example` en el repositorio precisamente
  por este motivo: la salvaguarda lo impidió, y en su lugar documentamos su contenido en el README.
  Ese bloqueo es la salvaguarda funcionando tal como está diseñada).

## Dónde está la evidencia de SDD (todo en markdown plano: léelo con cualquier cosa)

| Artefacto | Ruta |
| --- | --- |
| Contexto del proyecto y decisiones duraderas | `PROJECT_CONTEXT.md` |
| Especificaciones vivas de capacidades | `sdd-plus/specs/capabilities/` |
| El paquete de cambio de la construcción | `sdd-plus/changes/chefgraph-mvp/` |
| Estándares de ingeniería / seguridad / documentación | `sdd-plus/standards/` |
| Especificación de diseño original y diagrama de flujo | `docs/CHEFGRAPH_MASTER_DOC.md`, `docs/chefgraph_v1_2_flowchart.png` |

Nada de esto requiere ninguna herramienta para leerse. Abre los archivos en cualquier editor o en GitHub.

## ¿Quieres ver Drydock *en funcionamiento* (opcional)?

Como usas Claude Code, puedes experimentar el ciclo de vida en vivo. Las **skills, los comandos y
el subagente `verifier` de Drydock vienen incorporados** en `.claude/` de este repositorio, así que
se cargan solos al abrir la carpeta:

1. Abre esta carpeta `Chefgraph/` en **Claude Code**.
2. Ejecuta `/status` para ver el cambio activo (`chefgraph-mvp`) y sus tareas.
3. Ejecuta `/verify chefgraph-mvp` para verificar artefactos, cobertura de especificaciones y
   lanzar el subagente `verifier` independiente contra el código y los tests.
4. Explora las skills en `.claude/skills/` (architect, backend, testing, spec-sync…) y los comandos
   en `.claude/commands/` para ver los procedimientos operativos que siguió la construcción.

Los hooks deterministas (protección de secretos y seguridad de git) están en `.claude/hooks/`; se
activan automáticamente al instalar el plugin de Drydock, que además restaura el espacio de nombres
`/drydock:*`. Y si prefieres no abrir Claude Code en absoluto, no pasa nada: la demo y toda la
evidencia se sostienen por sí solas como archivos planos.
