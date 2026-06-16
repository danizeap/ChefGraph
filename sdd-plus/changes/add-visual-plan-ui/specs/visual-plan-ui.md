# Capacidad: UI Visual del Plan Vivo

Capability: visual-plan-ui

Hace OBSERVABLE el plan vivo: además del chat, una barra lateral muestra la fase actual (y qué hacer
ahora), los datos de usuario/servicio, los pasos del plan (criticidad, paso actual, completados) y los
ingredientes (en casa, faltantes, comprados, sustituciones), actualizándose en cada turno. Dos frentes
comparten el MISMO snapshot del backend: una app Streamlit (`ui.py`, vista dashboard) y la web en
tiempo real (`web/index.html` sobre `server.py`, que además empuja el check-in por silencio).

## Requisitos

### Requisito: Snapshot serializable del estado vivo
El sistema DEBE exponer una vista JSON-serializable del estado vivo (`ChefGraph.snapshot_ui()`) con
fase, usuario, servicio, plan (pasos con estado/criticidad/tiempo y paso actual), ingredientes y
mercado (sustituciones), leída de forma ATÓMICA bajo lock para no romper si el reloj de fondo está
mutando el estado a la vez.
> Cubre: design, mejora-post-entrega

#### Escenario: El snapshot refleja el estado tras un turno
- **CUANDO** se procesa un turno que define el plato y genera el plan
- **ENTONCES** `snapshot_ui()` devuelve la fase actual y la lista de pasos del plan, serializable a JSON

#### Escenario: Lectura atómica frente al reloj
- **CUANDO** el reloj de fondo y una lectura de snapshot coinciden durante la cocina activa
- **ENTONCES** el snapshot se lee bajo el mismo lock que los turnos y nunca observa un estado a medio actualizar

### Requisito: La UI visual renderiza el plan vivo y se actualiza por turno
El sistema DEBE pintar, en una barra lateral, la fase (con una pista de "qué hacer ahora"), el plan
(pasos con criticidad, paso actual resaltado, completados tachados) y los ingredientes (faltantes y
sustituciones), tanto en la app Streamlit como en la web en tiempo real.
> Cubre: T1, design, mejora-post-entrega

#### Escenario: El plan aparece al confirmarse
- **CUANDO** el usuario confirma un plato y se genera el plan
- **ENTONCES** la barra lateral muestra la receta y sus pasos con la criticidad de cada uno

#### Escenario: La sustitución de mercado es visible
- **CUANDO** en mercado un ingrediente se sustituye (p. ej. chorizo → panceta)
- **ENTONCES** la barra lateral muestra la sustitución como «~~chorizo~~ → panceta»

### Requisito: El flujo de la entrega permanece intacto (payload aditivo)
El sistema DEBE conservar el flujo documentado en la entrega: `server.py` sirve la web en
http://127.0.0.1:8000, el comando `demo` salta a cocina activa, y el check-in por silencio se sigue
empujando. El mensaje del WebSocket solo se AMPLÍA con un campo `estado` (no se quitan `tipo`/`fase`/`texto`).
> Cubre: F4, design

#### Escenario: La web sigue mostrando el check-in por silencio
- **CUANDO** el usuario escribe `demo` y luego se queda en silencio en el paso crítico
- **ENTONCES** la web entra en cocina activa, recibe un check-in proactivo y además pinta el plan en la barra lateral

### Requisito: LLM real con clave; modo demo sin clave
El sistema DEBE funcionar sin clave en modo demo (mock) y, al introducir una clave en la barra lateral
(o vía `.env`), reiniciar el cliente LLM (`reiniciar_cliente()`) para usar el proveedor real.
> Cubre: robustez, design

#### Escenario: Arranque sin clave
- **CUANDO** se abre la UI sin `OPENAI_API_KEY`
- **ENTONCES** el agente responde en modo demo (mock) y la UI lo indica claramente

#### Escenario: Clave introducida en caliente
- **CUANDO** el usuario pega su clave en la barra lateral
- **ENTONCES** el siguiente turno reinicia el cliente y usa el LLM real
