"""Tools del asistente. El LLM decide cuál usar según la descripción (docstring) de cada una."""
from langchain_core.tools import tool
from langchain_tavily import TavilySearch
import datetime
import re
import unicodedata

from ingest import get_vectorstore

_vs = None
FUENTES: list[str] = []   # fuentes devueltas por las tools (para la trazabilidad)


def vs():
    global _vs
    if _vs is None:
        _vs = get_vectorstore()
    return _vs


def _nombres_documentos() -> list[str]:
    metas = vs().get(include=["metadatas"])["metadatas"]
    return sorted({m["documento"] for m in metas})


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).replace(" pdf", "").strip()


def _resolver_documento(texto: str):
    """Permite que el LLM escriba el nombre de forma aproximada (tildes, guiones, mayúsculas, artículos)."""
    t = _norm(texto)
    nombres = _nombres_documentos()
    for n in nombres:
        nn = _norm(n)
        if t and (t in nn or nn in t):
            return n
    vacias = {"la", "el", "los", "las", "de", "del", "en"}
    palabras = [p for p in t.split() if p not in vacias]
    for n in nombres:
        if palabras and all(p in _norm(n) for p in palabras):
            return n
    return None


def _formatear(resultados) -> str:
    if not resultados:
        return "Sin resultados."
    bloques = []
    for doc, dist in resultados:
        d, p = doc.metadata["documento"], doc.metadata["pagina"]
        FUENTES.append(f"{d}, pág. {p}")
        bloques.append(f"[Documento: {d} | Página: {p} | Relevancia: {1 - dist:.2f}]\n{doc.page_content}")
    return "\n\n---\n\n".join(bloques)


@tool
def buscar_en_documentos(consulta: str, k: int = 4) -> str:
    """Búsqueda semántica en TODOS los PDFs de la colección. Úsala SIEMPRE primero ante cualquier
    pregunta del dominio. Devuelve los fragmentos más relevantes con documento, página y relevancia (0-1).
    Una relevancia menor a ~0.80 suele indicar que el tema no está en los documentos."""
    k = min(int(k), 4)
    return _formatear(vs().similarity_search_with_score(consulta, k=k))


@tool
def buscar_en_un_documento(documento: str, consulta: str, k: int = 4) -> str:
    """Búsqueda semántica restringida a UN solo documento (se puede escribir su nombre de forma aproximada).
    Útil cuando la pregunta menciona explícitamente una norma concreta."""
    nombre = _resolver_documento(documento)
    if not nombre:
        return f"No existe el documento '{documento}'. Disponibles: {', '.join(_nombres_documentos())}"
    k = min(int(k), 4)
    return _formatear(vs().similarity_search_with_score(consulta, k=k, filter={"documento": nombre}))


@tool
def leer_pagina(documento: str, pagina: int) -> str:
    """Devuelve el texto completo de una página concreta de un documento. Úsala cuando el usuario pida
    leer o verificar una página, o para ampliar el contexto de un fragmento ya encontrado."""
    nombre = _resolver_documento(documento)
    if not nombre:
        return f"No existe el documento '{documento}'. Disponibles: {', '.join(_nombres_documentos())}"
    res = vs().get(where={"$and": [{"documento": nombre}, {"pagina": int(pagina)}]},
                   include=["documents", "metadatas"])
    if not res["documents"]:
        return f"La página {pagina} de {nombre} no existe o no tiene texto."
    orden = sorted(zip(res["metadatas"], res["documents"]), key=lambda x: x[0].get("chunk", 0))
    FUENTES.append(f"{nombre}, pág. {int(pagina)}")
    return f"[Documento: {nombre} | Página: {int(pagina)}]\n" + "\n".join(t for _, t in orden)


@tool
def listar_documentos() -> str:
    """Lista los documentos disponibles en la colección con su número de páginas. Úsala cuando el
    usuario pregunte qué documentos o normas conoce el asistente."""
    metas = vs().get(include=["metadatas"])["metadatas"]
    info = {}
    for m in metas:
        info[m["documento"]] = max(info.get(m["documento"], 0), m["pagina"])
    return "\n".join(f"- {n} ({p} páginas)" for n, p in sorted(info.items()))


@tool
def calcular_multa(cantidad_smdlv: float, salario_minimo_mensual: float, descuento_pct: float = 0) -> str:
    """TOOL PROPIA DEL DOMINIO. Convierte una multa expresada en salarios mínimos diarios legales vigentes
    (SMDLV) a pesos colombianos. SMDLV = salario mínimo mensual / 30. Aplica descuento opcional (porcentaje 0-100,
    p. ej. 50 o 25 por pronto pago/curso). Requiere conocer el salario mínimo mensual vigente: si no se
    lo dieron, búscalo primero con buscar_en_web. La cantidad de SMDLV debe salir antes de los documentos."""
    smdlv = salario_minimo_mensual / 30
    bruto = cantidad_smdlv * smdlv
    desc = bruto * descuento_pct / 100
    total = bruto - desc
    return (f"SMDLV = ${salario_minimo_mensual:,.0f} / 30 = ${smdlv:,.2f}\n"
            f"Multa bruta = {cantidad_smdlv} x ${smdlv:,.2f} = ${bruto:,.0f}\n"
            f"Descuento ({descuento_pct}%) = ${desc:,.0f}\n"
            f"TOTAL A PAGAR = ${total:,.0f} COP")


_tavily = TavilySearch(max_results=4, topic="general")


@tool
def buscar_en_web(consulta: str) -> str:
    """Búsqueda en internet (Tavily). Úsala SOLO si buscar_en_documentos no encontró la respuesta
    (p. ej. datos vigentes como el salario mínimo, o normas que no están en los PDFs). Todo lo que
    devuelva es información EXTERNA a los documentos. Para datos vigentes, incluye el año actual en la consulta."""
    año = datetime.date.today().year
    patron_anio = re.compile(r"\b20\d{2}\b")
    if re.search(r"vigente|actual|hoy|ahora|[uú]ltimo", consulta, re.I):
        # dato vigente: el LLM suele escribir un año viejo de su memoria; se reemplaza por el actual
        sin_anio = patron_anio.sub("", consulta).strip()
        consulta = sin_anio + " " + str(año)
    elif not patron_anio.search(consulta):
        consulta = consulta + " " + str(año)
    try:
        res = _tavily.invoke({"query": consulta})
    except Exception as e:
        return f"Error en la búsqueda web: {e}"
    items = res.get("results", []) if isinstance(res, dict) else []
    if not items:
        return "La búsqueda web no devolvió resultados."
    bloques = []
    for r in items:
        FUENTES.append(r["url"])
        bloques.append(f"[FUENTE EXTERNA - WEB]\nTítulo: {r['title']}\nURL: {r['url']}\nContenido: {r['content']}")
    return "\n\n---\n\n".join(bloques)


TOOLS = [buscar_en_documentos, buscar_en_un_documento, leer_pagina, listar_documentos, calcular_multa, buscar_en_web]
TOOLS_POR_NOMBRE = {t.name: t for t in TOOLS}
