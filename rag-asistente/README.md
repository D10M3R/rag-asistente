# Lex – Asistente RAG multi-documento con tools y búsqueda web

Asistente conversacional que responde preguntas sobre **normativa de tránsito de Colombia** a partir de una colección de PDFs.
Decide por sí mismo qué *tool* usar (documentos, web con Tavily o tools propias) y cita siempre sus fuentes.

> Taller final – Aprendizaje Automático I – Especialización en Programación para Ciencia de Datos, UPTC.

## Integrantes
- Nombre completo 1
- Nombre completo 2
- Nombre completo 3

## Documentos usados
| # | Documento | Páginas | Fuente (URL) | Aporte |
|---|---|---|---|---|
| 1 | `docs/...pdf` | | | |
| 2 | `docs/...pdf` | | | |
| 3 | `docs/...pdf` | | | |
| | **Total** | **≥ 60** | | |

## Arquitectura
```mermaid
flowchart LR
    subgraph Ingesta [ingest.py - una sola vez]
        A[PDFs en docs/] --> B[pypdf: página por página]
        B --> C[Chunking 1000/150 + metadatos documento y página]
        C --> D[Embeddings multilingual-e5-small]
        D --> E[(ChromaDB persistente)]
    end
    subgraph Chat [asistente.py]
        U[Usuario] --> L[LLM Groq llama-3.3-70b]
        L -- decide tool --> T1[buscar_en_documentos / buscar_en_un_documento / leer_pagina / listar_documentos]
        L -- decide tool --> T2[calcular_multa - tool propia]
        L -- solo si no está en PDFs --> T3[buscar_en_web - Tavily]
        T1 --> E
        T1 & T2 & T3 --> L
        L --> R[Respuesta + Fuentes]
    end
```

## Tools
| Tool | Función |
|---|---|
| `buscar_en_documentos` | Búsqueda semántica en toda la colección (devuelve documento, página, relevancia) |
| `buscar_en_un_documento` | Búsqueda restringida a un PDF |
| `leer_pagina` | Texto completo de una página |
| `listar_documentos` | Catálogo de documentos |
| `calcular_multa` | **Tool propia**: convierte SMDLV a pesos (SMDLV = SMMLV/30) con descuento opcional |
| `buscar_en_web` | Tavily (`langchain-tavily`, `TavilySearch`), solo si los PDFs no contienen la respuesta |

## Decisiones de diseño
- **chunk_size = 1000 caracteres (~250 tokens):** un artículo normativo típico mide entre 400 y 1500 caracteres; con 1000 cada chunk conserva un tema completo sin diluir el significado en el embedding. Chunks más grandes mezclan artículos distintos; más pequeños separan la regla de sus excepciones.
- **chunk_overlap = 150 (15 %):** evita perder frases que caen en el borde entre dos chunks sin duplicar demasiado el índice.
- **Separadores:** se intenta cortar primero en `ARTÍCULO`, luego párrafo, luego frase.
- **Metadatos:** `documento`, `pagina` (1-indexada, la del PDF) y `chunk` en cada fragmento, para citar y para `leer_pagina`.
- **Embeddings:** `intfloat/multilingual-e5-small`, local, gratuito y bueno en español (usa prefijos `query:`/`passage:`).
- **Persistencia:** ChromaDB en `chroma_db/`; `ingest.py` no reprocesa si ya existe.
- **Bucle de tools manual** (no un agente prediseñado): hace explícito qué se llama y permite la trazabilidad.

## Instalación y ejecución
```bash
git clone <URL_DEL_REPO> && cd <repo>
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # y escriba GROQ_API_KEY y TAVILY_API_KEY
# copie sus PDFs en docs/
python ingest.py                 # crea la base vectorial (solo la primera vez; --rebuild para rehacerla)
python asistente.py              # chat; escriba "salir" para terminar
python run_bateria.py            # ejecuta preguntas.json y genera informe/resultados_bateria.md
```
Claves gratuitas: Groq en console.groq.com, Tavily en app.tavily.com. **Nunca** suba `.env`.

## Ejemplo de uso
```
Tú: ¿Qué documentos tienes?
  🔧 TOOL: listar_documentos
     args: {}
     fuentes: (ninguna)
Lex: ...
```
(Pegue aquí una captura/transcripción real con la traza de tools y las fuentes.)

## Batería de pruebas e informe
Ver carpeta [`informe/`](informe/).

## Uso de inteligencia artificial
Se usó Claude (Anthropic) para generar el esqueleto del código; el grupo revisó, probó y adaptó cada módulo. (Ajustar a la realidad del grupo.)
