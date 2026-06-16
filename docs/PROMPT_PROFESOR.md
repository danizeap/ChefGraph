# Prompt para pegar en Claude Code (profesor)

Clona el repo, ábrelo en **Claude Code** (Mac o Windows) y pega este mensaje. Claude Code te dará el
tour de Drydock, configurará tu clave y dejará la demo **viva** en su propia ventana.

---

```text
Hola Claude. Estoy evaluando este proyecto (ChefGraph). Quiero verlo funcionando, paso a paso:

1. TOUR DE DRYDOCK (proceso, antes que la demo): lee CLAUDE.md y docs/DRYDOCK.md y dame un resumen
   breve de qué es Drydock y cómo se usó SDD aquí. Muéstrame el rastro specs -> código (abre una
   capacidad de sdd-plus/specs/capabilities/ y dime dónde se implementa en chefgraph/) y el paquete
   de cambio sdd-plus/changes/chefgraph-mvp/. Si quieres, ejecuta /verify chefgraph-mvp.

2. ENTORNO: instala las dependencias con `pip install -r requirements.txt` (usa un venv si prefieres).

3. MI CLAVE: pídeme mi OPENAI_API_KEY y crea el archivo .env con LLM_PROVIDER=openai y mi clave.
   Comprueba con mi clave qué modelos tengo y usa el más capaz para PRE_COOKING_MODEL y
   ACTIVE_COOKING_MODEL (idealmente gpt-5.5; si no lo tengo, gpt-4o o gpt-4o-mini). El .env está en
   .gitignore, no se sube. (Si un hook te impide crear el .env, dame el contenido exacto y lo creo yo.)

4. ARRÁNCALO Y MANTENLO VIVO en su PROPIA ventana (que no se caiga al terminar tu turno):
   - En Mac:  ejecuta  `chmod +x run_server.command && open run_server.command`
     (se abre una Terminal independiente con el servidor; déjala abierta).
   - En Windows:  ejecuta  `run_server.bat`  (o dime que lo abra yo).
   Espera ~5 segundos y comprueba que http://127.0.0.1:8000 responde. Dame el enlace.

5. CÓMO PROBARLO: dime que abra http://127.0.0.1:8000 y le hable normal, p. ej.
   "quiero hacer pasta para 2, soy principiante". Para ver el check-in automático por silencio en
   ~5 segundos, que escriba: demo
```

---

> El servidor corre en su propia ventana de Terminal (no dentro de Claude Code), por eso **no se cae la
> conexión**. Para pararlo, cierra esa ventana.

> 🆕 **Opcional — UI visual del plan (Streamlit):** además del servidor del paso 4, hay una vista
> "dashboard" del plan vivo: `streamlit run ui.py` → http://localhost:8501 (o `run_ui.command` en Mac /
> `run_ui.bat` en Windows). Muestra fase, pasos e ingredientes en una barra lateral. Pega tu clave en la
> barra lateral o usa el mismo `.env`. No reemplaza la web del paso 4: es una cara distinta del mismo motor.
