"""Ejecuta la batería de preguntas de preguntas.json y genera informe/resultados_bateria.md
con tool(s) usadas y fuentes reales. La columna '¿Correcta?' y la respuesta real se verifican A MANO.

Uso: python run_bateria.py
"""
import json
from pathlib import Path

import config
from asistente import responder

preguntas = json.loads((config.BASE_DIR / "preguntas.json").read_text(encoding="utf-8"))
filas, detalle = [], []
for i, q in enumerate(preguntas, 1):
    print(f"[{i}/{len(preguntas)}] {q['pregunta']}")
    texto, trazas = responder([], q["pregunta"], verbose=False)   # historial vacío: preguntas independientes
    tools_usadas = ", ".join(t["tool"] for t in trazas) or "(ninguna)"
    fuentes = "; ".join(dict.fromkeys(f for t in trazas for f in t["fuentes"])) or "—"
    filas.append(f"| {i} | {q['tipo']} | {q['pregunta']} | {q['respuesta_esperada']} | {tools_usadas} | {fuentes} | POR VERIFICAR |")
    detalle.append(f"### {i}. {q['pregunta']}\n\n**Trazas:** `{json.dumps(trazas, ensure_ascii=False)}`\n\n**Respuesta del asistente:**\n\n{texto}\n")

out = ["# Resultados de la batería de pruebas\n",
       "| # | Tipo | Pregunta | Respuesta esperada | Tool(s) usada(s) | Fuentes citadas | ¿Correcta? |",
       "|---|---|---|---|---|---|---|", *filas, "\n## Respuestas completas\n", *detalle]
ruta = config.BASE_DIR / "informe" / "resultados_bateria.md"
ruta.write_text("\n".join(out), encoding="utf-8")
print(f"\nListo: {ruta}\nAhora verifique cada respuesta contra los PDFs y marque Sí / Parcial / No.")
