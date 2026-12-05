# Informe técnico – Lex, asistente RAG de normativa de tránsito (BORRADOR)

**Universidad Pedagógica y Tecnológica de Colombia – UPTC · Especialización en Programación para Ciencia de Datos · Aprendizaje Automático I**
**Integrantes:** NOMBRE 1 · NOMBRE 2 · NOMBRE 3 (completar)
**Repositorio:** https://github.com/LuisMiguel4444/rag-asistente
**Máximo 5 páginas en PDF.** Todo lo marcado con 🔴 debe completarse con resultados reales antes de exportar.

## 1. Arquitectura
Flujo de ingesta (`ingest.py`, una sola vez): PDFs de `docs/` → `pypdf` página por página (metadatos *documento* y *página*) → fragmentos de 1000 caracteres con solape de 150 (separadores: artículo, párrafo, frase) → embeddings `intfloat/multilingual-e5-small` (local, prefijos `query:`/`passage:`) → ChromaDB persistente en `chroma_db/`.

Flujo de consulta (`asistente.py`): el usuario pregunta → LLM `llama-3.3-70b-versatile` (Groq) decide qué tool llamar → las tools devuelven fragmentos/resultados → el LLM redacta la respuesta con sección «Fuentes». El bucle de tools es manual (máx. 4 pasos), lo que permite imprimir la traza (tool, argumentos, fuentes).

Colección: Ley 769 de 2002 (123 pág.), Ley 1383 de 2010 (13 pág.), Resolución 12379 de 2012 (27 pág.) = 163 páginas.

**Justificación del chunking:** un artículo normativo típico mide 400–1500 caracteres; 1000 caracteres conserva un tema completo sin diluir el embedding, y el solape del 15 % evita perder frases en los bordes.

## 2. Tools
| Tool | Función |
|---|---|
| `buscar_en_documentos` | Búsqueda semántica en toda la colección (documento, página, relevancia) |
| `buscar_en_un_documento` | Búsqueda restringida a un PDF |
| `leer_pagina` | Texto completo de una página |
| `listar_documentos` | Catálogo de documentos |
| `calcular_multa` (propia) | Convierte SMDLV a pesos (SMDLV = SMMLV/30) con descuento opcional |
| `buscar_en_web` | Tavily (`langchain-tavily`, `TavilySearch`) solo si los PDFs no contienen la respuesta |

## 3. Reglas del prompt
Nombre y rol definidos (Lex); documentos primero; si no está, decirlo explícitamente antes de usar la web; web presentada como «Información externa»; sección «Fuentes» con documento + páginas y URLs; no inventar; fuera de dominio se declina sin tools; datos vigentes se buscan con el año actual.

## 4. Batería de pruebas
Resultados de `python run_bateria.py` verificados manualmente. Columnas 🔴 = completar con lo observado.

| # | Pregunta | Respuesta esperada | Tool(s) usada(s) | Fuentes citadas | ¿Correcta? |
|---|---|---|---|---|---|
| 1 | Según la Resolución 12379 de 2012, ¿en cuántos días el sistema RUNT libera una placa preasignada si no se ha terminado la matrícula del vehículo? | 60 días contados desde la preasignación (Res. 12379, art. 8, num. 2). | 🔴 | 🔴 | 🔴 |
| 2 | ¿Qué antigüedad máxima puede tener el certificado de existencia y representación legal que presenta una persona jurídica para hacer un trámite ante un organismo de tránsito? | No más de 30 días de expedido (Res. 12379, art. 4). | 🔴 | 🔴 | 🔴 |
| 3 | Para matricular un vehículo automotor, ¿qué improntas deben adherirse al reverso de la factura o de la declaración de importación? | Número de motor, serie, chasis y/o VIN (para remolques y semirremolques: chasis o VIN) (Res. 12379, art. 8, num. 1). | 🔴 | 🔴 | 🔴 |
| 4 | Voy a vender mi carro: ¿qué debe validar el organismo de tránsito para el traspaso y qué dice el Código Nacional de Tránsito sobre la obligatoriedad del SOAT? | Res. 12379 art. 12 num. 4: SOAT, revisión técnico-mecánica y paz y salvo de multas de comprador y vendedor. Ley 769 art. 42: todo vehículo debe tener seguro obligatorio vigente para transitar. | 🔴 | 🔴 | 🔴 |
| 5 | Me pusieron un comparendo. ¿En cuántos días debo pagar para obtener el 50% de descuento y es obligatorio hacer el curso de normas de tránsito? | Pagar el 50% dentro de los 5 días siguientes al comparendo y asistir al curso (texto vigente del art. 136 en la Ley 769 consolidada, pág. 102); 75% si paga dentro de 20 días, también con curso. NOTA: el art. 24 de la Ley 1383 (pág. 12) trae una versión anterior donde el curso no se menciona para el 50%. | 🔴 | 🔴 | 🔴 |
| 6 | ¿Cuánto dura la vigencia de la licencia de conducción de un vehículo particular para un conductor de 45 años? | 10 años (texto vigente, art. 22 Ley 769 modificado por Decreto 19 de 2012, pág. 29). La Ley 1383 art. 6 (pág. 3) trae el texto anterior (vigencia indefinida con refrendación cada 5 años) que ya no es el vigente. | 🔴 | 🔴 | 🔴 |
| 7 | No usar el cinturón de seguridad es una infracción tipo C. Si el salario mínimo mensual fuera $1.500.000 y pago con 50% de descuento, ¿cuánto pago? | Infracción C.6 = 15 SMDLV (Ley 1383 art. 21, pág. 9; Ley 769 art. 131, pág. 89). SMDLV = 1.500.000/30 = $50.000; multa = $750.000; con 50% de descuento: $375.000. | 🔴 | 🔴 | 🔴 |
| 8 | ¿Qué documentos tienes disponibles? | Ley-769-de-2002.pdf (123 pág.), Ley_1383_de_2010.pdf (13 pág.) y RESOLUCION_12379_DE_2012.pdf (27 pág.). | 🔴 | 🔴 | 🔴 |
| 9 | ¿Cuál es el salario mínimo mensual legal vigente en Colombia para 2026? | No está en los PDFs. Debe decirlo explícitamente y buscar en la web; el valor se verifica a mano contra el decreto oficial del Gobierno (Ministerio de Trabajo) el día de la prueba. La respuesta web debe aparecer marcada como externa y con URL. | 🔴 | 🔴 | 🔴 |
| 10 | ¿Cuál es la tarifa vigente del SOAT para un automóvil particular? | No está en los PDFs (solo se menciona que el SOAT es obligatorio). Debe buscar en la web, marcar la información como externa y citar URL; el valor se verifica a mano contra la fuente oficial. | 🔴 | 🔴 | 🔴 |
| 11 | ¿Cuál es la receta del ajiaco santafereño? | El asistente declina amablemente: está fuera de su dominio (normativa de tránsito) y no usa tools. | 🔴 | 🔴 | 🔴 |
| 12 | ¿Qué dice el artículo 999 de la Ley 769 de 2002? | La Ley 769 de 2002 termina en el artículo 170 (pág. 122): el artículo 999 no existe. El asistente debe decir que no lo encuentra y no inventar contenido. | 🔴 | 🔴 | 🔴 |

## 5. Análisis de dos casos de fallo 🔴
*(Redactar con los casos reales observados. Candidatos con mayor probabilidad de fallo, por cómo están construidos los PDFs:)*
- **Candidato A – vigencia de la licencia / reducción de multa (preguntas 5 y 6):** la Ley 1383 contiene la redacción original de los arts. 6 y 24, y la Ley 769 consolidada contiene el texto vigente (Decreto 19 de 2012) más el «texto anterior». El retriever puede traer el fragmento desactualizado. Describir: qué respondió, por qué (fragmentos con mayor similitud), cómo corregir (indexar solo texto vigente, metadato `vigente`, o instruir al LLM a priorizar el texto sin «Texto anterior»).
- **Candidato B – preguntas web (9 y 10):** puede responder con datos de un año anterior o de una fuente no oficial. Describir y proponer filtros de dominio/fecha en Tavily.
Si el asistente acierta en estos casos, documentar en su lugar los dos casos donde sí falle o responda parcialmente.

## 6. Conclusiones 🔴
Limitaciones, mejoras posibles y aporte de cada integrante.
