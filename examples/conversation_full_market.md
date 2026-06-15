# ChefGraph — Caso 1 — Flujo completo con mercado y sustitucion

**Proveedor LLM:** `openai`  ·  **Escenario:** `caso1`

> 👤 **Usuario:** Quiero hacer pasta con tomate y chorizo para 2 personas. Soy principiante.

🍳 **ChefGraph** _(fase: pre_cocina)_: ¡Perfecto! Para guiarte bien: ¿qué equipo tienes disponible, por ejemplo olla, sartén, cuchillo, tabla y colador?

> 👤 **Usuario:** Tengo pasta y tomate en casa. Tengo una hornilla y una sarten.

🍳 **ChefGraph** _(fase: pre_cocina)_: Sí, es adaptable: con pasta, tomate, hornilla y sartén puedes hacer una versión simple. Para que sea “con chorizo” necesitas chorizo; si no tienes, cómpralo o sustitúyelo por embutido similar, atún, champiñones salteados, o haz pasta con tomate especiado.

Plan básico: cuece la pasta, dora el chorizo en la sartén, añade el tomate y deja reducir unos minutos, luego mezcla todo con la pasta.

> 👤 **Usuario:** Vale, dime que necesito comprar.

[ChefGraph] update 'mercado' ignorado: ValidationError
🍳 **ChefGraph** _(fase: pre_cocina)_: 1. Compra **chorizo**: con **100–150 g** basta para 2 personas.  
2. Opcional pero recomendable: **1 cebolla** y **1 diente de ajo** para dar más sabor.  
3. Revisa si tienes **sal** y un poco de **aceite**; si no, cómpralos también.  

Con lo que ya tienes (**pasta y tomate**) y comprando el **chorizo**, puedes hacer el plato.

> 👤 **Usuario:** No encontre chorizo en el supermercado.

🍳 **ChefGraph** _(fase: pre_cocina)_: Sustituye el chorizo por **panceta**: te dará grasa y sabor salado, pero **no tendrá el toque especiado/ahumado** típico del chorizo.

Para que quede bien compra, si puedes:
- **Panceta** en tiras o cubos
- **Ajo** o **cebolla** para dar más sabor
- Opcional: **pimentón** o **ají/picante** para acercarte al sabor del chorizo

Con pasta, tomate y panceta, el plato es viable: será una **pasta con tomate y panceta**, no exactamente con chorizo.

> 👤 **Usuario:** Perfecto, compre la panceta entonces. Creo que ya tengo todo.

🍳 **ChefGraph** _(fase: pre_cocina)_: Sí, con **pasta + tomate + panceta** ya puedes hacerlo, pero ojo: has sustituido el **chorizo por panceta**. Quedará menos especiado y ahumado, más salado y graso; igualmente muy rico.

Viabilidad: **sí, viable con hornilla**. Siguiente paso: cuando quieras, te guío para cocinarlo paso a paso.

> 👤 **Usuario:** Delantal puesto, estoy listo, empecemos!

🍳 **ChefGraph** _(fase: cocina_activa)_: ¡Perfecto, vamos! Primer paso: pon una olla con bastante agua en la hornilla, añade una buena pizca de sal y llévala a hervir.

Mientras se calienta, deja a mano la pasta, el tomate y la panceta.

> 👤 **Usuario:** Hecho el primer paso, que sigue?

🍳 **ChefGraph** _(fase: cocina_activa)_: Perfecto, primer paso hecho. Ahora prepara todo antes de encender más cosas:

- Saca una olla para la pasta y una sartén para la salsa.
- Ten a mano colador, cuchillo, tabla, cuchara y sal.
- Corta la panceta en tiras o cubitos pequeños.
- Si el tomate es entero, pícalo o tritúralo un poco; si ya es triturado, déjalo listo.

Cuando tengas esto preparado, seguimos con la cocción.

> 👤 **Usuario:** Listo, siguiente.

🍳 **ChefGraph** _(fase: cocina_activa)_: Hecho. Ahora dora el “chorizo”; como en tu lista aparece panceta, hazlo con panceta en trocitos.

Pon la sartén/olla a fuego medio, añade la panceta sin aceite y remueve 3–5 minutos hasta que suelte grasa y se vea dorada. No la quemes: si se oscurece muy rápido, baja el fuego.

> 👤 **Usuario:** Creo que ya esta el plato. Cerramos?

🍳 **ChefGraph** _(fase: cocina_activa)_: ¡Cerramos! Te quedó una **pasta con tomate y panceta**, adaptando la idea inicial de chorizo porque lo sustituimos por lo que tenías en casa.

Cambios hechos: **plan provisional generado** y **chorizo sustituido por panceta**.  
Consejo final: prueba sal antes de servir, porque la panceta ya aporta bastante sabor. Si puedes, termina con un chorrito de aceite de oliva o un poco de pimienta.

Para la próxima, una mejora sencilla: dorar bien la panceta al inicio y usar esa grasa para arrancar la salsa de tomate; queda mucho más sabrosa.


## Estado final relevante

- Receta: `pasta con tomate y chorizo en hornilla` · plan v3 · pasos: 8
- Viabilidad: `viable` · ready_to_cook: `True`
- Sustituciones: [{'de': 'chorizo', 'a': 'panceta', 'rol': 'grasa y sabor especiado/ahumado'}]

### change_log (2)

- v2 [pre_cocina] Plan provisional generado — planificacion inicial
- v3 [mercado] chorizo sustituido por panceta — no se encontro chorizo en el mercado

### cooking_log (4)

- t1 handoff: Delantal puesto; empieza la cocina activa. → cocina_activa
- t2 paso_completado: Confirmar chorizo o adaptación → ok
- t3 paso_completado: Preparar ingredientes y utensilios → ok
- t4 cierre: plato terminado → fin

## JSON vivo final

```json
{
  "fase_actual": "cocina_activa",
  "runtime": {
    "modelo_actual": "strong_realtime",
    "modo_operacion": "cocina_activa"
  },
  "usuario": {
    "nivel_cocina": "principiante",
    "rol_agente": null,
    "detalle_explicacion": null,
    "estado_actual": {
      "estres": null,
      "manos_ocupadas": false,
      "prefiere_respuestas_cortas": false
    }
  },
  "servicio": {
    "plato_deseado": "pasta con tomate y chorizo",
    "personas": 2,
    "ocasion": null,
    "tiempo_disponible_min": null,
    "presupuesto": null,
    "restricciones": [],
    "preferencias": []
  },
  "cocina_disponible": {
    "fuentes_calor": [
      "hornilla"
    ],
    "electrodomesticos": [],
    "utensilios": [
      "sartén"
    ],
    "capacidades": [],
    "limitaciones": []
  },
  "ingredientes": {
    "en_casa": [
      "pasta",
      "tomate",
      "panceta"
    ],
    "faltantes": [],
    "confirmados_finales": [
      "pasta",
      "tomate",
      "panceta"
    ]
  },
  "mercado": {
    "necesita_ir": true,
    "estado": "completado",
    "lista_compra": [],
    "comprado": [
      "panceta"
    ],
    "no_encontrado": [
      "chorizo",
      "chorizo"
    ],
    "sustituciones": [
      {
        "de": "chorizo",
        "a": "panceta",
        "rol": "grasa y sabor especiado/ahumado"
      }
    ],
    "presupuesto_afectado": false
  },
  "viabilidad": {
    "estado": "viable",
    "motivos": [
      "El usuario compró panceta como sustituto del chorizo.",
      "Con pasta, tomate y panceta disponibles, el plato adaptado es viable."
    ],
    "riesgos": [
      "No será exactamente pasta con tomate y chorizo; la panceta dará un sabor más suave y menos especiado."
    ],
    "decision": "adaptar",
    "propuesta": "Preparar pasta con tomate y panceta."
  },
  "plan_actual": {
    "version": 3,
    "receta_nombre": "pasta con tomate y chorizo en hornilla",
    "complejidad_global": "baja",
    "estrategia_ejecucion": "Plan adaptado para principiante y una sola hornilla: se prepara primero la salsa con chorizo, se reserva, luego se hierve la pasta y finalmente se mezcla todo. Si no se consigue chorizo, la receta sigue siendo viable como pasta con tomate.",
    "pasos": [
      {
        "id": 1,
        "nombre": "Confirmar chorizo o adaptación",
        "descripcion": "Consigue 120-150 g de chorizo para 2 personas. Si no puedes conseguirlo, continúa con pasta con tomate y, si tienes, añade aceite, ajo, pimentón o pimienta para dar más sabor.",
        "estado": "completado",
        "complejidad": "baja",
        "tiempo_estimado_min": 5,
        "atencion": "media",
        "criticidad": "media",
        "check_in_segundos": 60,
        "requiere_intervencion_activa": true,
        "requiere_confirmacion_usuario": true,
        "punto_no_retorno": false,
        "requiere": {
          "fuente_calor": null,
          "utensilios": [
            "lista de ingredientes"
          ]
        },
        "puede_hacerse_en_paralelo": false,
        "riesgos": [
          "empezar sin el ingrediente principal esperado",
          "comprar demasiado chorizo para 2 personas"
        ],
        "indicadores_exito": [
          "chorizo disponible o adaptación aceptada",
          "cantidad aproximada definida"
        ]
      },
      {
        "id": 2,
        "nombre": "Preparar ingredientes y utensilios",
        "descripcion": "Ten a mano la pasta, tomate, chorizo, sal y agua. Corta el chorizo en rodajas o cubos pequeños. Si el tomate es fresco, pícalo; si es triturado o en lata, déjalo listo para añadir.",
        "estado": "completado",
        "complejidad": "baja",
        "tiempo_estimado_min": 8,
        "atencion": "media",
        "criticidad": "media",
        "check_in_segundos": 120,
        "requiere_intervencion_activa": true,
        "requiere_confirmacion_usuario": false,
        "punto_no_retorno": false,
        "requiere": {
          "fuente_calor": null,
          "utensilios": [
            "cuchillo",
            "tabla",
            "plato o bol",
            "olla o sartén profunda",
            "cuchara"
          ]
        },
        "puede_hacerse_en_paralelo": false,
        "riesgos": [
          "cortes al manipular cuchillo",
          "no tener olla suficientemente grande",
          "olvidar medir la pasta"
        ],
        "indicadores_exito": [
          "chorizo cortado",
          "tomate listo",
          "utensilios preparados",
          "180-200 g de pasta separados para 2 personas"
        ]
      },
      {
        "id": 3,
        "nombre": "Dorar el chorizo",
        "descripcion": "Calienta una olla o sartén profunda en la hornilla a fuego medio. Añade el chorizo y cocínalo 3-5 minutos, removiendo, hasta que suelte grasa y se dore ligeramente.",
        "estado": "completado",
        "complejidad": "baja",
        "tiempo_estimado_min": 5,
        "atencion": "media",
        "criticidad": "media",
        "check_in_segundos": 60,
        "requiere_intervencion_activa": true,
        "requiere_confirmacion_usuario": false,
        "punto_no_retorno": false,
        "requiere": {
          "fuente_calor": "hornilla a fuego medio",
          "utensilios": [
            "olla o sartén profunda",
            "cuchara"
          ]
        },
        "puede_hacerse_en_paralelo": false,
        "riesgos": [
          "quemar el chorizo",
          "salpicaduras de grasa",
          "fuego demasiado alto"
        ],
        "indicadores_exito": [
          "chorizo ligeramente dorado",
          "olor tostado agradable",
          "grasa rojiza en el fondo"
        ]
      },
      {
        "id": 4,
        "nombre": "Hacer la salsa de tomate",
        "descripcion": "Añade el tomate al chorizo. Cocina a fuego medio-bajo durante 8-10 minutos, removiendo de vez en cuando. Si espesa demasiado, añade un chorrito de agua. Prueba antes de añadir sal porque el chorizo ya es salado.",
        "estado": "completado",
        "complejidad": "baja",
        "tiempo_estimado_min": 10,
        "atencion": "media",
        "criticidad": "media",
        "check_in_segundos": 120,
        "requiere_intervencion_activa": true,
        "requiere_confirmacion_usuario": false,
        "punto_no_retorno": false,
        "requiere": {
          "fuente_calor": "hornilla a fuego medio-bajo",
          "utensilios": [
            "olla o sartén profunda",
            "cuchara"
          ]
        },
        "puede_hacerse_en_paralelo": false,
        "riesgos": [
          "salsa demasiado salada",
          "salsa pegada al fondo",
          "tomate demasiado ácido si se cocina poco"
        ],
        "indicadores_exito": [
          "salsa más espesa",
          "chorizo integrado con el tomate",
          "sabor equilibrado"
        ]
      },
      {
        "id": 5,
        "nombre": "Reservar la salsa y hervir agua",
        "descripcion": "Pasa la salsa a un bol o plato y tapa ligeramente. En la misma olla, añade agua suficiente para cocer la pasta y llévala a ebullición. Añade sal cuando el agua esté caliente.",
        "estado": "completado",
        "complejidad": "baja",
        "tiempo_estimado_min": 8,
        "atencion": "media",
        "criticidad": "baja",
        "check_in_segundos": 180,
        "requiere_intervencion_activa": true,
        "requiere_confirmacion_usuario": false,
        "punto_no_retorno": false,
        "requiere": {
          "fuente_calor": "hornilla a fuego alto",
          "utensilios": [
            "olla",
            "bol o plato",
            "cuchara"
          ]
        },
        "puede_hacerse_en_paralelo": false,
        "riesgos": [
          "poca agua para la pasta",
          "olvidar salar el agua",
          "derramar salsa al reservarla"
        ],
        "indicadores_exito": [
          "salsa reservada",
          "agua hirviendo con burbujas grandes",
          "olla lista para la pasta"
        ]
      },
      {
        "id": 6,
        "nombre": "Cocer la pasta",
        "descripcion": "Añade la pasta al agua hirviendo y remueve al inicio para que no se pegue. Cocina el tiempo indicado en el paquete, normalmente 8-12 minutos. Empieza a revisar la textura 2 minutos antes del tiempo indicado.",
        "estado": "completado",
        "complejidad": "baja",
        "tiempo_estimado_min": 10,
        "atencion": "media",
        "criticidad": "baja",
        "check_in_segundos": 300,
        "requiere_intervencion_activa": true,
        "requiere_confirmacion_usuario": false,
        "punto_no_retorno": true,
        "requiere": {
          "fuente_calor": "hornilla a fuego medio-alto",
          "utensilios": [
            "olla",
            "cuchara",
            "colador o tapa para escurrir"
          ]
        },
        "puede_hacerse_en_paralelo": false,
        "riesgos": [
          "pasta pasada",
          "poca sal",
          "olla pequeña",
          "pasta pegada",
          "agua que se desborda"
        ],
        "indicadores_exito": [
          "pasta flexible pero no deshecha",
          "textura al dente o a tu gusto",
          "pasta no pegada"
        ]
      },
      {
        "id": 7,
        "nombre": "Escurrir y mezclar con la salsa",
        "descripcion": "Escurre la pasta, reservando un poco de agua de cocción si puedes. Devuelve la pasta a la olla, añade la salsa de tomate con chorizo y mezcla a fuego bajo 1-2 minutos. Si queda seca, añade una cucharada de agua de cocción.",
        "estado": "completado",
        "complejidad": "baja",
        "tiempo_estimado_min": 4,
        "atencion": "media",
        "criticidad": "media",
        "check_in_segundos": 60,
        "requiere_intervencion_activa": true,
        "requiere_confirmacion_usuario": false,
        "punto_no_retorno": false,
        "requiere": {
          "fuente_calor": "hornilla a fuego bajo",
          "utensilios": [
            "olla",
            "cuchara",
            "colador o tapa para escurrir"
          ]
        },
        "puede_hacerse_en_paralelo": false,
        "riesgos": [
          "quemar la salsa al recalentar",
          "pasta demasiado seca",
          "quemaduras al escurrir agua caliente"
        ],
        "indicadores_exito": [
          "pasta bien cubierta de salsa",
          "salsa caliente",
          "textura jugosa pero no aguada"
        ]
      },
      {
        "id": 8,
        "nombre": "Servir y ajustar",
        "descripcion": "Sirve en dos platos. Prueba y ajusta con una pizca de sal solo si hace falta. Si tienes queso rallado, pimienta o aceite de oliva, puedes añadir un poco al final.",
        "estado": "completado",
        "complejidad": "baja",
        "tiempo_estimado_min": 3,
        "atencion": "baja",
        "criticidad": "baja",
        "check_in_segundos": 60,
        "requiere_intervencion_activa": true,
        "requiere_confirmacion_usuario": false,
        "punto_no_retorno": false,
        "requiere": {
          "fuente_calor": null,
          "utensilios": [
            "platos",
            "tenedor o cuchara de servir"
          ]
        },
        "puede_hacerse_en_paralelo": false,
        "riesgos": [
          "añadir demasiada sal",
          "servir frío si se espera demasiado"
        ],
        "indicadores_exito": [
          "dos raciones servidas",
          "pasta caliente",
          "sabor equilibrado"
        ]
      }
    ]
  },
  "estado_cocina": {
    "paso_actual_id": 3,
    "pasos_completados": [
      1,
      2,
      3,
      4,
      5,
      6,
      7,
      8
    ],
    "pasos_pendientes": [],
    "criticidad_paso": "media",
    "silencio_permitido_segundos": 60,
    "ultima_interaccion": "2026-06-15T16:56:29"
  },
  "handoff": {
    "ready_to_cook": true,
    "bloqueantes": [],
    "condiciones_cumplidas": [
      "plato_o_alternativa_confirmada",
      "personas_confirmadas",
      "nivel_usuario_confirmado",
      "equipamiento_confirmado",
      "ingredientes_finales_confirmados",
      "restricciones_consideradas",
      "tiempo_presupuesto_considerados",
      "receta_viable",
      "plan_generado"
    ],
    "snapshot_delantal": {
      "receta": {
        "nombre": "Pasta con tomate y panceta",
        "nota": "El plato solicitado era pasta con tomate y chorizo, pero los ingredientes finales disponibles incluyen panceta en lugar de chorizo.",
        "viabilidad": "viable"
      },
      "personas": 2,
      "nivel": "principiante",
      "equipamiento": [
        "hornilla",
        "olla",
        "sartén o cazo",
        "cuchara",
        "colador"
      ],
      "ingredientes_finales": [
        {
          "ingrediente": "pasta",
          "cantidad_orientativa": "180-220 g"
        },
        {
          "ingrediente": "tomate",
          "cantidad_orientativa": "250-400 g, triturado, rallado o troceado"
        },
        {
          "ingrediente": "panceta",
          "cantidad_orientativa": "80-120 g"
        }
      ],
      "estrategia": [
        "Cocer la pasta en agua hirviendo con sal hasta que esté al dente.",
        "Mientras se cuece la pasta, dorar la panceta en una sartén o cazo para que suelte grasa y quede sabrosa.",
        "Añadir el tomate a la panceta y cocinar unos minutos hasta formar una salsa sencilla.",
        "Mezclar la pasta escurrida con la salsa, ajustando la textura con un poco de agua de cocción si hace falta.",
        "Servir caliente."
      ],
      "riesgos": [
        {
          "riesgo": "La panceta puede quedar demasiado salada o grasa.",
          "prevencion": "No añadir mucha sal a la salsa y retirar exceso de grasa si es necesario."
        },
        {
          "riesgo": "La pasta puede pasarse.",
          "prevencion": "Probarla 1-2 minutos antes del tiempo indicado en el paquete."
        },
        {
          "riesgo": "La salsa puede quedar muy espesa.",
          "prevencion": "Reservar un poco de agua de cocción de la pasta para aligerarla."
        },
        {
          "riesgo": "El tomate puede quedar ácido.",
          "prevencion": "Cocinarlo unos minutos y, si se permite, corregir con una pizca de azúcar o más tiempo de cocción."
        }
      ],
      "primer_paso": "Poner una olla con agua en la hornilla y llevarla a ebullición para cocer la pasta."
    }
  },
  "datos_pendientes": [],
  "change_log": [
    {
      "version": 2,
      "fase": "pre_cocina",
      "cambio": "Plan provisional generado",
      "motivo": "planificacion inicial",
      "impacto": "8 pasos"
    },
    {
      "version": 3,
      "fase": "mercado",
      "cambio": "chorizo sustituido por panceta",
      "motivo": "no se encontro chorizo en el mercado",
      "impacto": "La base pierde el punto especiado/ahumado; con panceta queda mas suave, ajusta con pimenton."
    }
  ],
  "cooking_log": [
    {
      "turno": 1,
      "evento": "handoff",
      "detalle": "Delantal puesto; empieza la cocina activa.",
      "paso_id": 1,
      "resultado": "cocina_activa"
    },
    {
      "turno": 2,
      "evento": "paso_completado",
      "detalle": "Confirmar chorizo o adaptación",
      "paso_id": 1,
      "resultado": "ok"
    },
    {
      "turno": 3,
      "evento": "paso_completado",
      "detalle": "Preparar ingredientes y utensilios",
      "paso_id": 2,
      "resultado": "ok"
    },
    {
      "turno": 4,
      "evento": "cierre",
      "detalle": "plato terminado",
      "paso_id": 3,
      "resultado": "fin"
    }
  ],
  "messages": [
    {
      "role": "user",
      "content": "Quiero hacer pasta con tomate y chorizo para 2 personas. Soy principiante."
    },
    {
      "role": "assistant",
      "content": "¡Perfecto! Para guiarte bien: ¿qué equipo tienes disponible, por ejemplo olla, sartén, cuchillo, tabla y colador?"
    },
    {
      "role": "user",
      "content": "Tengo pasta y tomate en casa. Tengo una hornilla y una sarten."
    },
    {
      "role": "assistant",
      "content": "Sí, es adaptable: con pasta, tomate, hornilla y sartén puedes hacer una versión simple. Para que sea “con chorizo” necesitas chorizo; si no tienes, cómpralo o sustitúyelo por embutido similar, atún, champiñones salteados, o haz pasta con tomate especiado.\n\nPlan básico: cuece la pasta, dora el chorizo en la sartén, añade el tomate y deja reducir unos minutos, luego mezcla todo con la pasta."
    },
    {
      "role": "user",
      "content": "Vale, dime que necesito comprar."
    },
    {
      "role": "assistant",
      "content": "1. Compra **chorizo**: con **100–150 g** basta para 2 personas.  \n2. Opcional pero recomendable: **1 cebolla** y **1 diente de ajo** para dar más sabor.  \n3. Revisa si tienes **sal** y un poco de **aceite**; si no, cómpralos también.  \n\nCon lo que ya tienes (**pasta y tomate**) y comprando el **chorizo**, puedes hacer el plato."
    },
    {
      "role": "user",
      "content": "No encontre chorizo en el supermercado."
    },
    {
      "role": "assistant",
      "content": "Sustituye el chorizo por **panceta**: te dará grasa y sabor salado, pero **no tendrá el toque especiado/ahumado** típico del chorizo.\n\nPara que quede bien compra, si puedes:\n- **Panceta** en tiras o cubos\n- **Ajo** o **cebolla** para dar más sabor\n- Opcional: **pimentón** o **ají/picante** para acercarte al sabor del chorizo\n\nCon pasta, tomate y panceta, el plato es viable: será una **pasta con tomate y panceta**, no exactamente con chorizo."
    },
    {
      "role": "user",
      "content": "Perfecto, compre la panceta entonces. Creo que ya tengo todo."
    },
    {
      "role": "assistant",
      "content": "Sí, con **pasta + tomate + panceta** ya puedes hacerlo, pero ojo: has sustituido el **chorizo por panceta**. Quedará menos especiado y ahumado, más salado y graso; igualmente muy rico.\n\nViabilidad: **sí, viable con hornilla**. Siguiente paso: cuando quieras, te guío para cocinarlo paso a paso."
    },
    {
      "role": "user",
      "content": "Delantal puesto, estoy listo, empecemos!"
    },
    {
      "role": "assistant",
      "content": "¡Perfecto, vamos! Primer paso: pon una olla con bastante agua en la hornilla, añade una buena pizca de sal y llévala a hervir.\n\nMientras se calienta, deja a mano la pasta, el tomate y la panceta."
    },
    {
      "role": "user",
      "content": "Hecho el primer paso, que sigue?"
    },
    {
      "role": "assistant",
      "content": "Perfecto, primer paso hecho. Ahora prepara todo antes de encender más cosas:\n\n- Saca una olla para la pasta y una sartén para la salsa.\n- Ten a mano colador, cuchillo, tabla, cuchara y sal.\n- Corta la panceta en tiras o cubitos pequeños.\n- Si el tomate es entero, pícalo o tritúralo un poco; si ya es triturado, déjalo listo.\n\nCuando tengas esto preparado, seguimos con la cocción."
    },
    {
      "role": "user",
      "content": "Listo, siguiente."
    },
    {
      "role": "assistant",
      "content": "Hecho. Ahora dora el “chorizo”; como en tu lista aparece panceta, hazlo con panceta en trocitos.\n\nPon la sartén/olla a fuego medio, añade la panceta sin aceite y remueve 3–5 minutos hasta que suelte grasa y se vea dorada. No la quemes: si se oscurece muy rápido, baja el fuego."
    },
    {
      "role": "user",
      "content": "Creo que ya esta el plato. Cerramos?"
    },
    {
      "role": "assistant",
      "content": "¡Cerramos! Te quedó una **pasta con tomate y panceta**, adaptando la idea inicial de chorizo porque lo sustituimos por lo que tenías en casa.\n\nCambios hechos: **plan provisional generado** y **chorizo sustituido por panceta**.  \nConsejo final: prueba sal antes de servir, porque la panceta ya aporta bastante sabor. Si puedes, termina con un chorrito de aceite de oliva o un poco de pimienta.\n\nPara la próxima, una mejora sencilla: dorar bien la panceta al inicio y usar esa grasa para arrancar la salsa de tomate; queda mucho más sabrosa."
    }
  ]
}
```
