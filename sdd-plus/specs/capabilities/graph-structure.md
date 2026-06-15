# Capacidad: Graph Structure

Capability: graph-structure

Esta capacidad es responsable de la propia topología de LangGraph: garantiza que ChefGraph se
ensambla como un grafo de estados real de LangGraph con al menos cuatro nodos funcionales y al
menos una arista condicional enrutada por LLM (requisito de la práctica T3), y que los dos
routers están conectados a aristas reales del grafo. No es responsable del comportamiento de los
nodos — es responsable de que el grafo se construya y se conecte correctamente.

## Requisitos

### Requisito: Topología mínima del grafo
El sistema DEBE construir ChefGraph como un grafo de LangGraph compilado con al menos cuatro nodos
funcionales distintos, un único punto de entrada definido, un terminal `END` alcanzable y al menos
una arista condicional.
> Cubre: T3

#### Escenario: El grafo compila con la estructura mínima requerida
- **CUANDO** se construye y compila el grafo ChefGraph
- **ENTONCES** registra al menos cuatro nodos con nombre (p. ej. `captura_intencion`, `evaluacion_viabilidad`, `plan_provisional`, `acompanamiento_paso_a_paso`, `cierre`), expone un nodo de entrada, puede alcanzar un terminal `END` y declara al menos una arista condicional

#### Escenario: El número de nodos y aristas es verificable, no solo implícito
- **CUANDO** se inspecciona el grafo compilado (registro de nodos / estructura representable)
- **ENTONCES** el número de nodos es `>= 4` y el número de aristas condicionales es `>= 1`, de modo que el requisito estructural pueda comprobarse en un test en lugar de asumirse

### Requisito: Aristas condicionales enrutadas por LLM
El sistema DEBE implementar sus ramificaciones mediante aristas condicionales cuyo nodo de destino
sea elegido por un router LLM (el router de pre-cocina y el router de cocina-activa), no por una
comprobación booleana codificada sobre un único campo de estado.
> Cubre: T2, T3

#### Escenario: La arista condicional de pre-cocina está enrutada por LLM
- **CUANDO** el grafo abandona el nodo router de pre-cocina
- **ENTONCES** el siguiente nodo se selecciona a partir del `next_node` inferido por el router (p. ej. `mercado`, `evaluacion_viabilidad`, `adaptacion_plato`, `confirmacion_final`) mediante una arista condicional de LangGraph, de modo que el mismo estado pueda enrutarse de forma distinta según la conversación

#### Escenario: La arista condicional de cocina-activa está enrutada por LLM
- **CUANDO** el grafo abandona el nodo router de cocina-activa
- **ENTONCES** el siguiente nodo se selecciona a partir del `next_node` inferido por el router activo (p. ej. `rescate_culinario`, `siguiente_paso`, `checkin_activo`, `cierre`) mediante una arista condicional

#### Escenario: La arista condicional tiene un destino de respaldo seguro
- **CUANDO** un router devuelve un `next_node` fuera de vocabulario o no parseable
- **ENTONCES** la arista condicional asigna la decisión a un nodo por defecto seguro (una rama que no avanza) en lugar de provocar un fallo o terminar el grafo
