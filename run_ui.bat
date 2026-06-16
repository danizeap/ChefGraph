@echo off
REM ChefGraph — interfaz visual del PLAN VIVO (Streamlit). Doble clic o ejecutalo en una terminal.
REM Dejalo ABIERTO mientras lo uses. Usa la configuracion de .env (OPENAI_API_KEY, PRE_/ACTIVE_COOKING_MODEL).
REM Sin clave funciona en modo demo (mock). Para el check-in por silencio en tiempo real usa run_server.bat.
cd /d "%~dp0"
echo.
echo  ChefGraph (UI visual del plan) arrancando...   abre en tu navegador:  http://localhost:8501
echo  (cierra esta ventana para parar)
echo.
python -m streamlit run ui.py
echo.
echo  La UI se detuvo. Si fue por un error, revisa los mensajes de arriba.
pause
