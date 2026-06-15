"""Configuracion de tests: fuerza el backend mock para que la suite corra sin clave."""

import os

os.environ["LLM_PROVIDER"] = "mock"
