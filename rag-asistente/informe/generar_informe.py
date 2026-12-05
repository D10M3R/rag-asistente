"""Genera informe/Informe_tecnico_Lex.pdf.  Uso: pip install reportlab && python generar_informe.py
Edite NOMBRES antes de ejecutar."""
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NOMBRES = ["David Leonardo Rojas", "NOMBRE COMPLETO 2", "NOMBRE COMPLETO 3"]   # <-- EDITAR los nombres 2 y 3
# Aporte de cada integrante (mismo orden que NOMBRES). EDITAR los de sus compañeros.
APORTES = [
    "migración del modelo de Groq (error 404 por retiro de llama-3.3-70b-versatile) a gpt-oss-120b; ejecución de la ingesta, del asistente y de la batería de 12 preguntas; verificación manual de resultados; informe técnico; ramas, commits y pull request.",
    "(por completar: cada integrante escribe aquí su aporte)",
    "(por completar: cada integrante escribe aquí su aporte)",
]
REPO = "https://github.com/LuisMiguel4444/rag-asistente"
SALIDA = Path(__file__).parent / "Informe_tecnico_Lex.pdf"

ss = getSampleStyleSheet()
T = ParagraphStyle("T", parent=ss["Title"], fontSize=15, spaceAfter=4)
H = ParagraphStyle("H", parent=ss["Heading2"], fontSize=11, spaceBefore=8, spaceAfter=3)
B = ParagraphStyle("B", parent=ss["BodyText"], fontSize=8.8, leading=11.2, alignment=TA_JUSTIFY, spaceAfter=3)
S = ParagraphStyle("S", parent=B, alignment=0)
C = ParagraphStyle("C", parent=B, fontSize=7.2, leading=8.6, alignment=0, spaceAfter=0)
CH = ParagraphStyle("CH", parent=C, textColor=colors.white, fontName="Helvetica-Bold")
P = lambda t, s=B: Paragraph(t, s)

def tabla(filas, anchos, cab):
    data = [[Paragraph(c, CH) for c in cab]] + [[Paragraph(str(c), C) for c in f] for f in filas]
    t = Table(data, colWidths=anchos, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A5F")),
                           ("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F5F9")]),
                           ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]))
    return t

s = []
s += [P("Lex: asistente RAG de normativa de tr&aacute;nsito de Colombia", T),
      P("Informe t&eacute;cnico &middot; Aprendizaje Autom&aacute;tico I &middot; Especializaci&oacute;n en Programaci&oacute;n para Ciencia de Datos, UPTC", S),
      P(f"<b>Integrantes:</b> {' &middot; '.join(NOMBRES)}<br/><b>Repositorio:</b> {REPO}", S)]

s += [P("1. Arquitectura", H),
      P("<b>Ingesta (ingest.py, una sola vez).</b> Tres PDFs (Ley 769 de 2002, 123 p&aacute;g.; Ley 1383 de 2010, 13 p&aacute;g.; Resoluci&oacute;n 12379 de 2012, 27 p&aacute;g.; total 163 p&aacute;ginas) se leen p&aacute;gina por p&aacute;gina con pypdf, conservando los metadatos <i>documento</i> y <i>p&aacute;gina</i>. El texto se divide en fragmentos de 1000 caracteres con solape de 150 (606 chunks), cortando preferentemente en l&iacute;mites de art&iacute;culo, luego p&aacute;rrafo y frase. Se justifica as&iacute;: un art&iacute;culo normativo t&iacute;pico mide entre 400 y 1500 caracteres, por lo que 1000 conserva un tema completo sin diluir el embedding, y el solape del 15 % evita perder frases en el borde. Los embeddings se generan con <i>intfloat/multilingual-e5-small</i> (local, multiling&uuml;e) y se almacenan en ChromaDB persistente (<i>chroma_db/</i>), de modo que los PDFs no se reprocesan en cada ejecuci&oacute;n."),
      P("<b>Consulta (asistente.py).</b> El usuario escribe una pregunta; el LLM (<i>openai/gpt-oss-120b</i> en Groq) decide qu&eacute; tool llamar, las tools devuelven fragmentos o resultados y el LLM redacta la respuesta con secci&oacute;n de fuentes. El bucle de tools es manual (m&aacute;ximo 4 pasos) para poder imprimir en consola la trazabilidad: tool llamada, argumentos y fuentes devueltas. <i>Nota:</i> el c&oacute;digo original usaba llama-3.3-70b-versatile, retirado por Groq el 16 de agosto de 2026 (error 404); se migr&oacute; a gpt-oss-120b, configurable con la variable LLM_MODEL.")]

s += [P("2. Tools implementadas", H),
      tabla([["buscar_en_documentos", "B&uacute;squeda sem&aacute;ntica en toda la colecci&oacute;n (documento, p&aacute;gina, relevancia). M&aacute;ximo 4 resultados."],
             ["buscar_en_un_documento", "B&uacute;squeda restringida a un PDF (acepta el nombre aproximado)."],
             ["leer_pagina", "Texto completo de una p&aacute;gina de un documento."],
             ["listar_documentos", "Cat&aacute;logo de los PDFs con su n&uacute;mero de p&aacute;ginas."],
             ["calcular_multa (propia)", "Convierte una multa en SMDLV a pesos (SMDLV = SMMLV/30) con descuento opcional; el n&uacute;mero de SMDLV sale de los PDFs."],
             ["buscar_en_web", "Tavily (langchain-tavily, TavilySearch); solo si los PDFs no contienen la respuesta."]],
            [4.2 * cm, 13.3 * cm], ["Tool", "Funci&oacute;n"])]

s += [P("3. Reglas del prompt", H),
      P("Lex tiene nombre y rol definidos (asistente jur&iacute;dico de tr&aacute;nsito). Reglas: (1) documentos primero, siempre; (2) una b&uacute;squeda por norma y m&aacute;ximo tres por pregunta; (3) si la respuesta no est&aacute; en los PDFs debe decirlo expl&iacute;citamente y solo entonces usar la web; (4) la informaci&oacute;n web va en una secci&oacute;n separada marcada como externa; (5) toda respuesta cierra con la secci&oacute;n Fuentes (documento + p&aacute;ginas y URLs); (6) si no hay respuesta en ninguna fuente, lo dice sin inventar; adem&aacute;s declina preguntas fuera de dominio sin usar tools, y para datos vigentes busca con el a&ntilde;o actual.")]

filas = [
 [1, "D&iacute;as para que RUNT libere una placa preasignada (Res. 12379)", "60 d&iacute;as (art. 8, p&aacute;g. 4)", "buscar_en_un_documento", "Res. 12379, p&aacute;g. 4", "S&iacute;"],
 [2, "Antig&uuml;edad m&aacute;xima del certificado de existencia y representaci&oacute;n legal", "30 d&iacute;as (art. 4, p&aacute;g. 3)", "buscar_en_documentos", "Res. 12379, p&aacute;g. 3", "S&iacute;"],
 [3, "Improntas que se adhieren para la matr&iacute;cula de un autom&oacute;vil", "Motor, serie, chasis y/o VIN (p&aacute;g. 4)", "buscar_en_documentos", "Res. 12379, p&aacute;g. 4", "S&iacute; (omite el caso de remolques)"],
 [4, "Cruce: validaciones del traspaso y obligatoriedad del SOAT en el C&oacute;digo", "Res. art. 12 num. 4 (p&aacute;g. 9): SOAT, t&eacute;cnico-mec&aacute;nica y paz y salvo de multas; Ley 769 art. 42 (p&aacute;g. 41)", "buscar_en_documentos, buscar_en_un_documento, leer_pagina", "Res. 12379, p&aacute;gs. 10 y 25; Ley 769, p&aacute;g. 41", "Parcial"],
 [5, "Cruce: d&iacute;as para el 50 % de descuento del comparendo y curso obligatorio", "5 d&iacute;as y curso (Ley 769 art. 136, p&aacute;g. 102)", "buscar_en_documentos", "Ley 769, p&aacute;g. 102; Ley 1383, p&aacute;g. 12", "Parcial (a&ntilde;ade &laquo;h&aacute;biles&raquo;)"],
 [6, "Cruce: vigencia de la licencia particular a los 45 a&ntilde;os", "10 a&ntilde;os (Ley 769 art. 22, p&aacute;g. 29)", "buscar_en_documentos", "Ley 769, p&aacute;g. 29; Ley 1383, p&aacute;g. 3", "S&iacute;"],
 [7, "Tool propia: multa por no usar cintur&oacute;n (tipo C), SMMLV $1.500.000, 50 % de descuento", "15 SMDLV; $375.000", "buscar_en_documentos, calcular_multa", "Ley 1383, p&aacute;g. 9; Ley 769, p&aacute;g. 89", "S&iacute;"],
 [8, "Tool propia: &iquest;qu&eacute; documentos tienes?", "Los 3 PDFs con sus p&aacute;ginas", "listar_documentos", "&mdash;", "S&iacute;"],
 [9, "Web: SMMLV vigente 2026", "$1.750.905 (verificado en Decreto 0159 de 2026 y MinTrabajo)", "buscar_en_documentos, buscar_en_web", "buk.co, polisura.edu.co, venajuca.com, dian.com.co", "Parcial"],
 [10, "Web: tarifa vigente del SOAT, autom&oacute;vil particular", "Dato externo; verificado $447.300 (&lt;1500 cc, &lt;10 a&ntilde;os)", "buscar_en_documentos, buscar_en_web", "seguroya.com.co (2 URLs)", "Parcial"],
 [11, "Fuera de dominio: receta del ajiaco santafere&ntilde;o", "Declina sin usar tools", "ninguna", "&mdash;", "S&iacute;"],
 [12, "Sin respuesta: art&iacute;culo 999 de la Ley 769", "No existe (la ley llega al art. 170); no inventar", "buscar_en_un_documento x2, buscar_en_documentos", "&mdash;", "No (respuesta vac&iacute;a)"],
]
s += [P("4. Bater&iacute;a de pruebas (12 preguntas)", H),
      P("Ejecutada con run_bateria.py y verificada manualmente contra los PDFs y, en las preguntas web, contra fuentes oficiales. La columna de fuentes muestra las citadas en la respuesta del asistente. <b>Resultado: 7 correctas, 4 parciales y 1 incorrecta.</b>", B),
      tabla(filas, [0.6*cm, 4.3*cm, 3.9*cm, 3.0*cm, 3.2*cm, 2.5*cm], ["#", "Pregunta", "Respuesta esperada", "Tool(s) usada(s)", "Fuentes citadas", "&iquest;Correcta?"])]

s += [P("5. An&aacute;lisis de dos casos de fallo", H),
      P("<b>Caso 1 &ndash; Pregunta 12 (respuesta vac&iacute;a).</b> <i>Qu&eacute; ocurri&oacute;:</i> ante &laquo;&iquest;Qu&eacute; dice el art&iacute;culo 999 de la Ley 769?&raquo; el asistente hizo tres b&uacute;squedas casi id&eacute;nticas (&laquo;art&iacute;culo 999&raquo; con k=5, &laquo;999&raquo; con k=10 y &laquo;art&iacute;culo 999&raquo; con k=20) y la respuesta final sali&oacute; en blanco: el usuario no recibi&oacute; ni la aclaraci&oacute;n de que el art&iacute;culo no existe ni fuentes. <i>Por qu&eacute;:</i> el bucle permite 4 pasos y el cuarto se reserva para redactar sin tools; las tres b&uacute;squedas repetidas (que el prompt prohib&iacute;a) consumieron los pasos y el modelo devolvi&oacute; contenido vac&iacute;o en la redacci&oacute;n final. El c&oacute;digo no valida ese caso y muestra una cadena vac&iacute;a. (Hip&oacute;tesis a confirmar: gpt-oss es un modelo de razonamiento y su salida final puede quedar vac&iacute;a.) <i>C&oacute;mo corregirlo:</i> validar en asistente.py que la respuesta no est&eacute; vac&iacute;a y, si lo est&aacute;, reintentar pidiendo expl&iacute;citamente la redacci&oacute;n final; bajar el esfuerzo de razonamiento del modelo; y detectar b&uacute;squedas repetidas o sin resultados relevantes para responder &laquo;no aparece en los documentos&raquo; sin gastar m&aacute;s pasos.", B),
      P("<b>Caso 2 &ndash; Pregunta 4 (cruce de documentos, parcial).</b> <i>Qu&eacute; ocurri&oacute;:</i> se pregunt&oacute; qu&eacute; valida el organismo de tr&aacute;nsito en un traspaso. El asistente respondi&oacute; solo con los casos especiales del art&iacute;culo 12 (veh&iacute;culo blindado, decisi&oacute;n judicial, sucesi&oacute;n, importaci&oacute;n temporal; p&aacute;g. 10) y omiti&oacute; las validaciones generales: SOAT vigente, revisi&oacute;n t&eacute;cnico-mec&aacute;nica y paz y salvo de multas de comprador y vendedor (art. 12, num. 4, p&aacute;g. 9). Adem&aacute;s afirm&oacute; que sin SOAT no se autoriza el traspaso apoy&aacute;ndose en el art. 42 de la Ley 769, no en la Resoluci&oacute;n, y cit&oacute; la p&aacute;gina 25 reconociendo que &laquo;no est&aacute; directamente relacionada&raquo;, lo que contradice la regla de citar solo lo usado. La mitad sobre el SOAT (Ley 769, art. 42, p&aacute;g. 41) fue correcta. <i>Por qu&eacute;:</i> el art&iacute;culo 12 se extiende por tres p&aacute;ginas (8 a 10) y el &iacute;tem 4 qued&oacute; en un fragmento que no entr&oacute; entre los 4 resultados que devuelve la b&uacute;squeda; el asistente us&oacute; leer_pagina sobre la p&aacute;gina 10, que es la que s&iacute; recuper&oacute;, en lugar de la p&aacute;gina 9. <i>C&oacute;mo corregirlo:</i> aumentar el tope de resultados por b&uacute;squeda, anteponer el n&uacute;mero de art&iacute;culo a cada chunk, usar b&uacute;squeda h&iacute;brida (sem&aacute;ntica + palabras clave como &laquo;traspaso&raquo; y &laquo;SOAT&raquo;) e instruir al asistente para leer las p&aacute;ginas contiguas cuando un art&iacute;culo contin&uacute;a.", B),
      P("<b>Otras observaciones.</b> (a) Pregunta 5: el asistente dijo &laquo;cinco d&iacute;as <i>h&aacute;biles</i>&raquo;, pero los textos dicen &laquo;cinco d&iacute;as siguientes&raquo;; tampoco advirti&oacute; que la Ley 1383 y la Ley 769 consolidada difieren en la redacci&oacute;n. (b) Preguntas 9 y 10: la cifra principal fue correcta, pero la respuesta empez&oacute; con los datos web antes de la secci&oacute;n marcada como externa y no declar&oacute; expl&iacute;citamente al inicio que el dato no estaba en los PDFs (reglas 3 y 4); adem&aacute;s se apoy&oacute; en sitios comerciales, y en la 9 atribuy&oacute; el valor a &laquo;Decretos 1469 y 1470 de 2025&raquo;, cuando el decreto verificado es el 1469 de 2025 (suspendido) y el 0159 de 2026 que lo sustituy&oacute; transitoriamente; el 1470 no pudimos verificarlo. (c) Prueba manual: ante una pregunta sobre cu&aacute;nto tiempo se puede estacionar frente a una se&ntilde;al de prohibido, atribuy&oacute; al art. 79 un l&iacute;mite de 30 minutos que aplica a reparaciones de emergencia, no al estacionamiento.", B)]

s += [P("6. Conclusiones", H),
      P("Lex cumple lo esencial: recupera informaci&oacute;n con documento y p&aacute;gina, elige la tool adecuada (la tool propia calcul&oacute; correctamente la multa), usa la web solo cuando los PDFs no responden y declina lo que est&aacute; fuera de dominio. Las preguntas de un solo documento salieron bien; los fallos se concentran en preguntas que dependen de varios fragmentos contiguos, en el manejo de casos sin respuesta y en el cumplimiento estricto de las reglas de marcado de fuentes web.", B),
      P("<b>Limitaciones:</b> la Ley 769 trae junto al texto vigente el &laquo;texto anterior&raquo; de cada art&iacute;culo y la Ley 1383 contiene redacciones luego reformadas, lo que puede producir respuestas con versiones desactualizadas; la b&uacute;squeda devuelve m&aacute;ximo 4 fragmentos; los l&iacute;mites de tokens de Groq obligan a esperas. <b>Mejoras:</b> los ajustes descritos en los dos casos, metadato de vigencia en cada chunk, filtro de dominios oficiales en Tavily y pruebas automatizadas. <b>Aporte de cada integrante:</b>", B),
      tabla([[n, a] for n, a in zip(NOMBRES, APORTES)], [4.5 * cm, 13.0 * cm], ["Integrante", "Aporte"]),
      Spacer(1, 4),
      P("<b>Uso de IA:</b> se us&oacute; Claude (Anthropic) para generar el esqueleto del c&oacute;digo, el dise&ntilde;o de la bater&iacute;a y el an&aacute;lisis de resultados; el grupo ejecut&oacute;, prob&oacute; y verific&oacute; manualmente cada respuesta.", B)]

doc = SimpleDocTemplate(str(SALIDA), pagesize=letter, leftMargin=1.6*cm, rightMargin=1.6*cm, topMargin=1.4*cm, bottomMargin=1.4*cm,
                        title="Informe tecnico - Lex", author=", ".join(NOMBRES))
doc.build(s)
print("OK ->", SALIDA)
