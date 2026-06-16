# Capacidad: RAG sobre Base de Conocimiento — Delta (recuperación estructurada)

Capability: knowledge-base-rag

Delta que añade recuperación ESTRUCTURADA (idea de YesChef): puntuación ponderada por campo, top-K por
categoría y lista de FUENTES, materializada una vez por turno en el estado para trazabilidad.

## Requisitos

### Requisito: Recuperación estructurada con scoring y fuentes
El sistema DEBE ofrecer `recuperar_estructurado(...)` que puntúa `data/*.json` por varios campos (pesos),
devuelve el top-K por categoría ordenado por relevancia y la lista de `sources` que aportaron.
> Cubre: T1, mejora-post-entrega

#### Escenario: Relevancia y fuentes
- **CUANDO** se recupera para "sellar la carne sin quemar"
- **ENTONCES** la técnica "sellar carne" rankea arriba y `sources` incluye `techniques.json`

### Requisito: Materialización por turno en el estado
El sistema DEBE materializar el contexto recuperado en `state.retrieval_context` una vez por turno, con
sus `sources`, para que la UI lo muestre y los nodos puedan consumirlo.
> Cubre: design

#### Escenario: El turno deja fuentes en el estado
- **CUANDO** el usuario menciona una técnica o plato en su mensaje
- **ENTONCES** `state.retrieval_context.sources` queda poblado y se ve en la UI "Ruta & RAG"
