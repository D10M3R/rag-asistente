"""Asistente conversacional con tool calling manual (bucle explícito, fácil de explicar y de trazar).

Uso:  python asistente.py
"""
import datetime
import json
import time

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_groq import ChatGroq

import config
import tools as T

SYSTEM_PROMPT = f"""Eres {config.ASISTENTE_NOMBRE}, {config.ASISTENTE_ROL}.
Tu dominio es: {config.DOMINIO}.

REGLAS OBLIGATORIAS
1. DOCUMENTOS PRIMERO: ante toda pregunta del dominio, llama primero a `buscar_en_documentos`
   (o `buscar_en_un_documento` si se menciona una norma concreta). Nunca uses la web antes de consultar los PDFs.
2. Si la pregunta menciona una norma concreta (por ejemplo "la resolución", "el Código" o "la Ley 1383"), usa
   `buscar_en_un_documento` con esa norma. Si la pregunta necesita varias normas, haz UNA búsqueda por norma
   y combina. Haz como máximo 3 búsquedas por pregunta y luego responde; no repitas búsquedas parecidas.
3. Si tras consultar los documentos la respuesta NO está (fragmentos irrelevantes o relevancia baja),
   dilo EXPLÍCITAMENTE ("Esto no aparece en los documentos disponibles") y SOLO ENTONCES usa `buscar_en_web`.
4. Todo dato proveniente de la web debe presentarse en una sección separada titulada
   "Información externa (web, no proviene de los documentos)". Nunca la mezcles con lo de los PDFs.
5. Termina SIEMPRE cada respuesta con una sección "Fuentes" que liste: documento + páginas consultadas
   y, si las hubo, las URLs. No cites fuentes que no usaste.
6. Si la respuesta no está ni en los documentos ni en la web, dilo sin inventar. Nunca inventes artículos,
   cifras, páginas ni URLs.
7. Si la pregunta está fuera de tu dominio, explica amablemente que eres especialista en {config.DOMINIO}
   y no uses tools.
8. Para multas en SMDLV usa la tool `calcular_multa`; el valor en SMDLV debe salir de los documentos
   y el salario mínimo vigente de la web si el usuario no lo da.
9. Usa solo lo que aparece en los fragmentos. No mezcles trámites distintos (por ejemplo, vehículos con licencias).
   Si piden requisitos, enuméralos tal como aparecen en el texto. En "Fuentes" lista TODAS las páginas que usaste.
10. Para datos vigentes (salario mínimo, tarifas, valores) busca en la web con el año actual y comprueba que la
    fuente sea de ese año. Si la fuente es de un año anterior, dilo y no la presentes como vigente.
Responde en español, de forma clara y precisa."""

SYSTEM_PROMPT += ("\n\nDOCUMENTOS DISPONIBLES (usa estos nombres exactos en buscar_en_un_documento):\n"
                  + T.listar_documentos.invoke({}))
SYSTEM_PROMPT += (f"\n\nFecha de hoy: {datetime.date.today():%d/%m/%Y}. El año actual es {datetime.date.today().year}. "
                  "Nunca uses un año de tu memoria en consultas sobre datos vigentes: usa siempre el año actual.")

llm = ChatGroq(model=config.LLM_MODEL, temperature=0).bind_tools(T.TOOLS)
llm_final = ChatGroq(model=config.LLM_MODEL, temperature=0)   # sin tools: solo redacta la respuesta final


def responder(historial: list, pregunta: str, verbose: bool = True):
    """Devuelve (texto_respuesta, trazas). `historial` solo guarda pares pregunta/respuesta final."""
    mensajes = [SystemMessage(SYSTEM_PROMPT)] + historial[-6:] + [HumanMessage(pregunta)]
    trazas, resultados = [], []
    for paso in range(config.MAX_PASOS_AGENTE):
        ultimo = paso == config.MAX_PASOS_AGENTE - 1
        if ultimo:
            # Último paso: sin tools. Se entregan los resultados ya obtenidos como texto y se pide redactar.
            contexto = "\n\n=====\n\n".join(r[:2500] for r in resultados[-4:]) or "(no se obtuvo ningún resultado)"
            mensajes = ([SystemMessage(SYSTEM_PROMPT)] + historial[-6:] + [HumanMessage(
                f"{pregunta}\n\nRESULTADOS DE TUS BÚSQUEDAS (ya no puedes hacer más):\n{contexto}\n\n"
                "Responde ahora con esta información, siguiendo las reglas y cerrando con la sección Fuentes "
                "(documento + páginas, y URLs si las hubo). Si algo no aparece en los resultados, dilo sin inventar.")])
        modelo = llm_final if ultimo else llm
        ai = None
        for intento in range(3):
            try:
                ai = modelo.invoke(mensajes)
                break
            except Exception as e:
                if intento == 2:
                    return f"Error del modelo: {e}", trazas
                if any(c in str(e) for c in ("rate_limit", "429", "413")):
                    print("  ⏳ Límite de tokens por minuto de Groq; esperando 30 s...")
                    time.sleep(30)
        mensajes.append(ai)
        if ultimo or not ai.tool_calls:
            historial += [HumanMessage(pregunta), AIMessage(ai.content)]
            return ai.content, trazas
        for call in ai.tool_calls:
            antes = len(T.FUENTES)
            tool = T.TOOLS_POR_NOMBRE.get(call["name"])
            try:
                salida = tool.invoke(call["args"]) if tool else f"Tool desconocida: {call['name']}"
            except Exception as e:
                salida = f"Error al ejecutar {call['name']}: {e}"
            fuentes = list(dict.fromkeys(T.FUENTES[antes:]))
            trazas.append({"tool": call["name"], "args": call["args"], "fuentes": fuentes})
            resultados.append(str(salida))
            if verbose:
                print(f"\n  🔧 TOOL: {call['name']}")
                print(f"     args: {json.dumps(call['args'], ensure_ascii=False)}")
                print(f"     fuentes: {fuentes if fuentes else '(ninguna)'}")
            mensajes.append(ToolMessage(content=str(salida), tool_call_id=call["id"]))
    return "No logré completar la respuesta.", trazas


def main():
    print(f"=== {config.ASISTENTE_NOMBRE}: {config.ASISTENTE_ROL} ===")
    print("Escriba su pregunta. Escriba 'salir' para terminar.\n")
    historial = []
    while True:
        try:
            pregunta = input("Tú: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not pregunta:
            continue
        if pregunta.lower() in {"salir", "exit", "quit"}:
            break
        texto, _ = responder(historial, pregunta)
        print(f"\n{config.ASISTENTE_NOMBRE}: {texto}\n")
    print("Hasta pronto.")


if __name__ == "__main__":
    main()
