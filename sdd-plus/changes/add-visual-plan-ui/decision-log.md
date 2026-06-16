# Decision Log

## Change

add-visual-plan-ui

## Decisions

| Date | Decision | Reason | Alternatives Considered |
| --- | --- | --- | --- |
| 2026-06-16 | Base = nuestro backend; portar solo la cara visual de Pablo | Su YesChef es un backend paralelo con esquema de estado distinto (dict vs Pydantic; `esperados`/`route`/`planned_action` que no tenemos); adoptarlo entero tiraría nuestras mejoras endurecidas (silencio en tiempo real, QA de cocina, delantal deliberado). Portar la cara visual da lo mejor de ambos | Adoptar YesChef entero; reescribir desde cero |
| 2026-06-16 | Dos interfaces, un motor (WebSocket :8000 + Streamlit :8501), reutilizando un único `snapshot_ui()` | Streamlit es petición/respuesta y no puede EMPUJAR el check-in por silencio (nuestra característica estrella); la web sí. Cada una luce una fortaleza distinta del mismo backend | Solo Streamlit; solo WebSocket |
| 2026-06-16 | Sin proveedor Groq | Los modelos gratis pequeños (p. ej. llama-3.1-8b) no cumplen los contratos JSON de los routers ni la extracción de estado; romperían el agente | Incluir Groq como opción gratis (como en la versión de Pablo) |
| 2026-06-16 | No tocar el flujo congelado de la entrega; el payload del WebSocket solo se AMPLÍA con `estado` | El prompt ya entregado al profesor depende de `run_server` → http://127.0.0.1:8000 → `demo` → check-in. El profesor recibirá un correo avisando de la mejora, pero lo entregado sigue funcionando idéntico | Rehacer la web por completo; cambiar puerto/comando |
