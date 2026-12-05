# Lex – Asistente RAG multi-documento con tools y búsqueda web

Asistente conversacional que responde preguntas sobre **normativa de tránsito de Colombia** a partir de una colección de PDFs.
Decide por sí mismo qué _tool_ usar (documentos, web con Tavily o tools propias) y cita siempre sus fuentes.

> Taller final – Aprendizaje Automático I – Especialización en Programación para Ciencia de Datos, UPTC.

## Integrantes

- Luis Miguel Rodriguez (GitHub: [@LuisMiguel4444](https://github.com/LuisMiguel4444))
- David Leonardo Rojas Leon
- NOMBRE COMPLETO 3 — _completar_

## Documentos usados

| #   | Documento                           | Páginas | Fuente                                                                                                                                                 | Aporte                                                                                                                               |
| --- | ----------------------------------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------ |
| 1   | `docs/Ley-769-de-2002.pdf`          | 123     | Código Nacional de Tránsito Terrestre, versión consolidada de Lexbase (incluye notas de modificación y «texto anterior») — _completar URL de descarga_ | Marco general: licencias, seguros obligatorios (SOAT), revisión técnico-mecánica, infracciones, multas y procedimiento de comparendo |
| 2   | `docs/Ley_1383_de_2010.pdf`         | 13      | Función Pública, EVA Gestor Normativo — _completar URL de descarga_                                                                                    | Reforma al Código: requisitos y vigencia de la licencia, tabla de multas A–E (SMLDV), reducción de multas                            |
| 3   | `docs/RESOLUCION_12379_DE_2012.pdf` | 27      | Ministerio de Transporte — _completar URL de descarga_                                                                                                 | Trámites ante organismos de tránsito: inscripción RUNT, matrícula, traspaso, traslado, duplicados                                    |
|     | **Total**                           | **163** |                                                                                                                                                        |                                                                                                                                      |

**Cómo se complementan:** la Ley 769 fija las reglas generales, la Ley 1383 las reforma (multas, licencias) y la Resolución 12379 define el procedimiento y los requisitos de los trámites. Por ejemplo, el traspaso de un vehículo (Res. 12379, art. 12) exige SOAT y paz y salvo de multas, que se definen en la Ley 769 y la Ley 1383.

> ⚠️ **Limitación conocida:** la Ley 769 consolidada incluye, junto al texto vigente de cada artículo, el «texto anterior» de versiones previas, y la Ley 1383 contiene redacciones que luego fueron modificadas (por ejemplo, vigencia de la licencia, art. 6 de la Ley 1383 frente al art. 22 de la Ley 769 modificado por el Decreto 19 de 2012). Esto puede generar respuestas con la versión equivocada; ver el análisis de casos de fallo en `informe/`.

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
        U[Usuario] --> L[LLM Groq gpt-oss-120b]
        L -- decide tool --> T1[buscar_en_documentos / buscar_en_un_documento / leer_pagina / listar_documentos]
        L -- decide tool --> T2[calcular_multa - tool propia]
        L -- solo si no está en PDFs --> T3[buscar_en_web - Tavily]
        T1 --> E
        T1 & T2 & T3 --> L
        L --> R[Respuesta + Fuentes]
    end
```

## Tools

| Tool                     | Función                                                                                 |
| ------------------------ | --------------------------------------------------------------------------------------- |
| `buscar_en_documentos`   | Búsqueda semántica en toda la colección (devuelve documento, página, relevancia)        |
| `buscar_en_un_documento` | Búsqueda restringida a un PDF                                                           |
| `leer_pagina`            | Texto completo de una página                                                            |
| `listar_documentos`      | Catálogo de documentos                                                                  |
| `calcular_multa`         | **Tool propia**: convierte SMDLV a pesos (SMDLV = SMMLV/30) con descuento opcional      |
| `buscar_en_web`          | Tavily (`langchain-tavily`, `TavilySearch`), solo si los PDFs no contienen la respuesta |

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

> 🔴 **PENDIENTE:** pegar aquí una transcripción **real** de una ejecución (salida de `python asistente.py`), con la traza de tools y las fuentes. Formato esperado de la traza:

```
Tú: <pregunta>

  🔧 TOOL: buscar_en_un_documento
     args: {"documento": "...", "consulta": "..."}
     fuentes: ['<documento>.pdf, pág. N']

Lex: <respuesta>

Fuentes
- <documento>.pdf, pág. N
```

## Batería de pruebas e informe

- Preguntas y respuestas esperadas (verificadas contra los PDFs, con página): [`preguntas.json`](preguntas.json) — 12 preguntas que cubren los 5 tipos exigidos (un documento, cruce de documentos, tool propia, web, fuera de dominio) más una pregunta sin respuesta.
- Resultados de la ejecución: `informe/resultados_bateria.md` (se genera con `python run_bateria.py`; la columna «¿Correcta?» se marca a mano).
- Informe técnico: [`informe/`](informe/).

## Uso de inteligencia artificial

Se usó Claude (Anthropic) para generar el esqueleto del código; el grupo revisó, probó y adaptó cada módulo. (Ajustar a la realidad del grupo.)
