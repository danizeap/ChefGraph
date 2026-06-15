# Conversaciones de prueba (transcripciones reales)

Cada archivo es una corrida **real** del agente (`LLM_PROVIDER=openai`, modelo `gpt-5.5`), no mock.
Reproducible con: `python app.py --scenario casoN` (o `--scenario caso1 --json` para volcar el JSON vivo).

| Archivo | Caso | Qué demuestra |
| --- | --- | --- |
| [conversation_full_market.md](conversation_full_market.md) | Caso 1 | Flujo completo: intención → plan → mercado (**chorizo→panceta** vía RAG, versionado en `change_log`) → reevaluación → **delantal/handoff** → cocina activa paso a paso → **cierre**. Incluye el JSON vivo final. |
| [conversation_non_viable.md](conversation_non_viable.md) | Caso 2 | Plato **no viable** (Beef Wellington sin horno) → veredicto honesto → **alternativa ejecutable**. |
| [conversation_scale.md](conversation_scale.md) | Caso 3 | Problema de **escala** (risotto para 10 con olla pequeña y una hornilla) → estrategia **por tandas**. |
| [conversation_active_error.md](conversation_active_error.md) | Caso 4 | **Error a mitad de cocción** ("se me quemó el ajo") → **rescate culinario** + actualización de `change_log`/`cooking_log`. |
| [conversation_silence.md](conversation_silence.md) | Caso 5 | **Silencio simple** (cortar cebolla → esperar) vs **silencio crítico** (sellar carne → check-in activo). |
| [conversation_qa.md](conversation_qa.md) | Consulta | **"GPT para cocina"**: preguntas libres, investigación y sugerencias de platos (`consulta_general`). |
