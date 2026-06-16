#!/usr/bin/env bash
# ChefGraph — interfaz visual del PLAN VIVO (Streamlit). En Mac: doble clic o ejecutalo en Terminal.
# Dejalo ABIERTO mientras lo uses. Usa .env (OPENAI_API_KEY, PRE_/ACTIVE_COOKING_MODEL).
# Sin clave funciona en modo demo (mock). Para el check-in por silencio en tiempo real usa run_server.command.
cd "$(dirname "$0")"
echo ""
echo "  ChefGraph (UI visual del plan) arrancando...   abre en tu navegador:  http://localhost:8501"
echo "  (cierra esta ventana para parar)"
echo ""
python3 -m streamlit run ui.py
echo ""
read -p "  Pulsa Enter para cerrar... " _
