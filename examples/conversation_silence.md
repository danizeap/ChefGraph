# ChefGraph — Caso 5 — Silencio simple vs silencio critico

**Proveedor LLM:** `openai`  ·  **Escenario:** `caso5`

> 👤 **Usuario:** Quiero hacer un filete con cebolla pochada para 2, nivel intermedio, tengo todo, una hornilla y una sarten.

🍳 **ChefGraph** _(fase: pre_cocina)_: Viable. Con una hornilla y una sartén puedes hacerlo sin problema: primero pochas la cebolla a fuego medio-bajo y luego, en la misma sartén, marcas los filetes para aprovechar los jugos. Solo organiza tiempos para que la cebolla quede hecha antes de subir el fuego para la carne.

> 👤 **Usuario:** Generame el plan, por favor.

🍳 **ChefGraph** _(fase: pre_cocina)_: 1. **Preparar ingredientes:** corta 2 cebollas en juliana fina, sala los filetes por ambos lados y déjalos atemperar 10–15 min si vienen fríos de nevera.  
2. **Pochar la cebolla:** en una sartén con aceite, cocina la cebolla a fuego medio-bajo con una pizca de sal durante 20–30 min, removiendo. Si se seca, añade un chorrito de agua.  
3. **Reservar la cebolla:** cuando esté blanda y dorada suave, retírala o apártala a un lado de la sartén.  
4. **Hacer los filetes:** sube el fuego a medio-alto, añade un poco de aceite si hace falta y cocina los filetes 1–3 min por lado según grosor y punto deseado.  
5. **Juntar y terminar:** devuelve la cebolla encima de los filetes 1 min para que se integren los jugos. Ajusta sal y pimienta.  
6. **Servir:** sirve caliente, idealmente con pan, patatas o arroz si quieres acompañamiento.

**Falta comprar:** nada; tienes todo lo necesario.

> 👤 **Usuario:** Listo, delantal puesto, empecemos!

🍳 **ChefGraph** _(fase: cocina_activa)_: Perfecto. Primer paso: saca los filetes de la nevera, sécalos bien con papel y déjalos atemperar 15–20 min; mientras, corta la cebolla en pluma fina.  

Sala los filetes justo antes de cocinarlos, no ahora, para que doren mejor.

> 👤 **Usuario:** Estoy cortando la cebolla, voy lento.

🍳 **ChefGraph** _(fase: cocina_activa)_: Vas bien, no hay prisa: la cebolla puede esperar sin problema mientras la cortas. Termina tranquilo/a y avísame cuando la tengas lista para pasar a pocharla.

> 👤 **Usuario:** Vale, ahora estoy sellando la carne.

🍳 **ChefGraph** _(fase: cocina_activa)_: Perfecto. ¿Cómo va el sellado: ya tiene costra dorada por ambos lados o aún está soltando jugo?

Si ves mucha agua en la sartén, sube un poco el fuego y no lo muevas 1–2 min; para dorar bien, el filete debe estar lo más seco posible.


## Estado final relevante

- Receta: `Filete con cebolla pochada` · plan v2 · pasos: 8
- Viabilidad: `viable` · ready_to_cook: `True`
- Sustituciones: []

### change_log (1)

- v2 [pre_cocina] Plan provisional generado — planificacion inicial

### cooking_log (1)

- t1 handoff: Delantal puesto; empieza la cocina activa. → cocina_activa
