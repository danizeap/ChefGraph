#!/usr/bin/env bash
# ChefGraph — arranca el servidor web (Nivel 3) y lo mantiene VIVO en su propia ventana.
# En Mac: doble clic en este archivo (o ejecutalo en una Terminal). Dejalo ABIERTO mientras lo uses.
# Usa la configuracion de .env (LLM_PROVIDER, OPENAI_API_KEY, PRE_/ACTIVE_COOKING_MODEL).
cd "$(dirname "$0")"
echo ""
echo "  ChefGraph arrancando...   abre en tu navegador:  http://127.0.0.1:8000"
echo "  (cierra esta ventana para parar el servidor)"
echo ""
python3 -m uvicorn server:app --host 127.0.0.1 --port 8000
echo ""
echo "  El servidor se detuvo. Si fue por un error, revisa los mensajes de arriba."
read -p "  Pulsa Enter para cerrar... " _
