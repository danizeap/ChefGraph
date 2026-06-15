# Capacidad: Silencio Wall-Clock (Tiempo Real)

Capability: wall-clock-silence

Hace que el seguimiento de silencios de la cocina activa sea dirigido por **reloj real**, no solo por
mensajes. Un "evento de silencio" se inyecta cuando transcurre la ventana del paso activo sin
interaccion, y se enruta de forma DETERMINISTA por criticidad. Tres drivers comparten el mismo nucleo:
input con timeout (CLI, Nivel 1), reloj de fondo (`RelojSesion`, Nivel 2) y servidor asincrono que
empuja avisos (`server.py`, Nivel 3; la voz es el mismo nucleo con deteccion de actividad de voz).

## Requisitos

### Requisito: Enrutado determinista del evento de silencio
El sistema DEBE, ante un evento de silencio durante la cocina activa, decidir SIN llamar al LLM:
`checkin_activo` si el paso activo es critico (o punto de no retorno), o `esperar` (dejar en paz) si
es de baja atencion.
> Cubre: F4, design

#### Escenario: Silencio en paso critico
- **CUANDO** se inyecta un evento de silencio (`EVENTO_SILENCIO`) y `estado_cocina.criticidad_paso` es `"alta"`
- **ENTONCES** el router de cocina activa elige `checkin_activo` sin invocar al LLM

#### Escenario: Silencio en paso simple
- **CUANDO** se inyecta un evento de silencio y la criticidad del paso es baja
- **ENTONCES** el router elige `esperar` y no interrumpe innecesariamente al usuario

### Requisito: Ventana de silencio basada en tiempo real
El sistema DEBE medir el silencio con tiempo real (reloj monotono) y disparar el evento cuando el
tiempo sin interaccion supera `estado_cocina.silencio_permitido_segundos` (derivado de
`paso.check_in_segundos`), solo en pasos criticos.
> Cubre: F4, design

#### Escenario: El reloj dispara en un paso critico tras la ventana
- **CUANDO** el usuario no interactua durante mas tiempo que la ventana en un paso critico
- **ENTONCES** el driver inyecta el evento de silencio y se entrega un check-in proactivo

#### Escenario: El reloj no molesta en pasos simples
- **CUANDO** transcurre la ventana en un paso de baja atencion
- **ENTONCES** no se dispara ningun check-in (se reinicia el contador de silencio)

### Requisito: Concurrencia segura entre reloj y usuario
El sistema DEBE serializar las invocaciones del grafo cuando el reloj de fondo y la entrada del
usuario coinciden, para no corromper el estado vivo.
> Cubre: design

#### Escenario: Reloj y mensaje simultaneos
- **CUANDO** el reloj de fondo y un mensaje del usuario invocan un turno a la vez
- **ENTONCES** las invocaciones se serializan con un lock y el estado vivo permanece consistente
