# ChefGraph — Caso 4 — Error durante la cocina (ajo quemado)

**Proveedor LLM:** `openai`  ·  **Escenario:** `caso4`

> 👤 **Usuario:** Estoy haciendo una salsa de tomate con ajo para 2, nivel principiante, tengo todo en casa, una hornilla y una sarten.

🍳 **ChefGraph** _(fase: pre_cocina)_: Es **adaptable**: con solo tomate y ajo sí puedes hacer una salsa básica, pero necesito asumir que tienes **sartén pequeña u olla, cuchillo y algo para remover**.

Si los tienes, haz esto: pica el ajo y el tomate, pon la sartén a **fuego medio-bajo**, cocina el ajo 30 segundos y añade el tomate. Deja que se deshaga y reduzca hasta textura de salsa, removiendo de vez en cuando. Si tienes **aceite y sal**, úsalos: mejorará mucho el resultado.

> 👤 **Usuario:** Vale, generame el plan paso a paso.

🍳 **ChefGraph** _(fase: pre_cocina)_: Plan para una salsa de tomate con ajo (2 personas):

1. Lava los tomates y córtalos en trozos pequeños.  
2. Pela 1–2 dientes de ajo y pícalos fino.  
3. Pon una sartén u olla en la hornilla con un chorrito de aceite.  
4. Sofríe el ajo a fuego bajo 30–60 segundos, sin dejar que se queme.  
5. Añade el tomate, una pizca de sal y cocina a fuego medio-bajo 15–20 minutos, removiendo a veces.  
6. Aplasta el tomate con una cuchara para que quede más salsa.  
7. Prueba y ajusta sal; si está muy ácido, puedes añadir una pizca de azúcar si tienes.

Falta comprar: aceite y sal, si no tienes en casa. Opcional: azúcar, albahaca u orégano.

> 👤 **Usuario:** Delantal puesto, listo, empecemos!

🍳 **ChefGraph** _(fase: cocina_activa)_: ¡Perfecto! Lava bien los tomates y pélalos si quieres una salsa más suave; si no, déjales la piel.

Luego córtalos en trozos pequeños y pela 1–2 dientes de ajo. Colócalo todo cerca de la hornilla para empezar a cocinar.

> 👤 **Usuario:** Se me quemo el ajo! que hago?

🍳 **ChefGraph** _(fase: cocina_activa)_: Sácalo ya del fuego. Retira y tira todo el ajo quemado: si se queda, amarga la salsa.

1. Pon otra vez la sartén a fuego bajo.
2. Añade el tomate lavado y troceado.
3. Cocina 10–15 min, removiendo.
4. Si tienes más ajo, pon solo un poquito al final 1 minuto; si no, sigue sin ajo.


## Estado final relevante

- Receta: `salsa de tomate con ajo` · plan v3 · pasos: 7
- Viabilidad: `adaptable` · ready_to_cook: `True`
- Sustituciones: []

### change_log (2)

- v2 [pre_cocina] Plan provisional generado — planificacion inicial
- v3 [cocina_activa] Rescate: Se me quemo el ajo! que hago? — incidente durante la coccion

### cooking_log (2)

- t1 handoff: Delantal puesto; empieza la cocina activa. → cocina_activa
- t2 cambio_plan: Rescate: Se me quemo el ajo! que hago? → ajuste de paso
