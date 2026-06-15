@echo off
REM ChefGraph — arranca el servidor web (Nivel 3) y lo mantiene VIVO en esta ventana.
REM Doble clic, o ejecutalo en una terminal. Dejalo ABIERTO mientras lo uses.
REM Usa la configuracion de .env (LLM_PROVIDER, OPENAI_API_KEY, PRE_/ACTIVE_COOKING_MODEL).
cd /d "%~dp0"
echo.
echo  ChefGraph arrancando...   abre en tu navegador:  http://127.0.0.1:8000
echo  (cierra esta ventana para parar el servidor)
echo.
python -m uvicorn server:app --host 127.0.0.1 --port 8000
echo.
echo  El servidor se detuvo. Si fue por un error, revisa los mensajes de arriba.
pause
