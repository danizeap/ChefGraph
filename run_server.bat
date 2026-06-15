@echo off
REM Lanza el servidor web de ChefGraph (Nivel 3) de forma estable.
REM Haz doble clic en este archivo, o ejecutalo desde una terminal.
REM Deja esta ventana ABIERTA mientras lo uses; cierrala para parar el servidor.

cd /d "%~dp0"
set LLM_PROVIDER=openai
set PRE_COOKING_MODEL=gpt-5.5
set ACTIVE_COOKING_MODEL=gpt-5.5

echo.
echo  ChefGraph esta arrancando...
echo  Abre en tu navegador:  http://127.0.0.1:8000
echo  (cierra esta ventana para parar el servidor)
echo.

python -m uvicorn server:app --host 127.0.0.1 --port 8000

echo.
echo  El servidor se detuvo. Revisa los mensajes de arriba si fue por un error.
pause
