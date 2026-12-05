"""Configuración central del asistente. Para cambiar de dominio, edite solo este archivo y la carpeta docs/."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
DOCS_DIR = BASE_DIR / "docs"
DB_DIR = BASE_DIR / "chroma_db"          # base vectorial persistente (ignorada por git)
COLLECTION = "documentos"

# Chunking (justificación en README, sección "Decisiones de diseño")
CHUNK_SIZE = 1000      # ~250 tokens: cabe un artículo típico de norma sin diluir el tema
CHUNK_OVERLAP = 150    # 15 %: evita perder frases que quedan en el borde entre chunks

# Modelos
EMBEDDING_MODEL = "intfloat/multilingual-e5-small"   # multilingüe, 512 tokens, local y gratuito
LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")  # Groq

# Identidad del asistente (requisito 1 del prompt)
ASISTENTE_NOMBRE = "Lex"
ASISTENTE_ROL = "asistente jurídico especializado en normativa de tránsito y transporte de Colombia"
DOMINIO = "normativa de tránsito de Colombia (Código Nacional de Tránsito, licencias de conducción, comparendos y sanciones)"

MAX_PASOS_AGENTE = 4   # máximo de rondas de tools por pregunta
