"""Ingesta: PDFs -> páginas -> chunks (con metadatos) -> embeddings -> ChromaDB persistente.

Uso:
    python ingest.py            # crea la base si no existe
    python ingest.py --rebuild  # la borra y la reconstruye
"""
import re
import shutil
import sys

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

import config


class E5Embeddings(HuggingFaceEmbeddings):
    """E5 exige prefijos 'passage:' / 'query:' para rendir bien."""

    def embed_documents(self, texts):
        return super().embed_documents([f"passage: {t}" for t in texts])

    def embed_query(self, text):
        return super().embed_query(f"query: {text}")


def get_embeddings():
    return E5Embeddings(
        model_name=config.EMBEDDING_MODEL,
        encode_kwargs={"normalize_embeddings": True},
    )


def get_vectorstore():
    return Chroma(
        collection_name=config.COLLECTION,
        embedding_function=get_embeddings(),
        persist_directory=str(config.DB_DIR),
        collection_metadata={"hnsw:space": "cosine"},
    )


def limpiar(texto: str) -> str:
    texto = re.sub(r"-\n(\w)", r"\1", texto)      # une palabras cortadas por guion al final de línea
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip()


def cargar_paginas():
    """Una Document por página, con metadatos documento y pagina (1-indexada)."""
    paginas, resumen = [], {}
    pdfs = sorted(config.DOCS_DIR.glob("*.pdf"))
    if not pdfs:
        sys.exit(f"No hay PDFs en {config.DOCS_DIR}. Copie allí sus documentos.")
    for pdf in pdfs:
        reader = PdfReader(str(pdf))
        n = 0
        for i, page in enumerate(reader.pages, start=1):
            texto = limpiar(page.extract_text() or "")
            if texto:
                paginas.append(Document(page_content=texto, metadata={"documento": pdf.name, "pagina": i}))
                n += 1
        resumen[pdf.name] = (len(reader.pages), n)
    return paginas, resumen


def dividir(paginas):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
        # prioriza cortar en límites de artículo, luego párrafo, luego frase
        separators=["\nARTÍCULO ", "\nArtículo ", "\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(paginas)  # hereda los metadatos de cada página
    contador = {}
    for c in chunks:
        clave = (c.metadata["documento"], c.metadata["pagina"])
        c.metadata["chunk"] = contador.get(clave, 0)
        contador[clave] = c.metadata["chunk"] + 1
    return chunks


def main():
    rebuild = "--rebuild" in sys.argv
    if config.DB_DIR.exists() and not rebuild:
        print(f"La base vectorial ya existe en {config.DB_DIR}. Use --rebuild para recrearla.")
        return
    if config.DB_DIR.exists():
        shutil.rmtree(config.DB_DIR)

    paginas, resumen = cargar_paginas()
    total_pag = sum(r[0] for r in resumen.values())
    print("\nDocumentos cargados:")
    for nombre, (tot, con_texto) in resumen.items():
        aviso = "  <-- ¿PDF escaneado? revise" if con_texto < tot * 0.8 else ""
        print(f"  - {nombre}: {tot} páginas ({con_texto} con texto){aviso}")
    print(f"Total: {len(resumen)} documentos, {total_pag} páginas")
    if len(resumen) < 3 or total_pag < 60:
        print("ATENCIÓN: el taller exige >= 3 PDFs y >= 60 páginas en conjunto.")

    chunks = dividir(paginas)
    print(f"Chunks generados: {len(chunks)} (size={config.CHUNK_SIZE}, overlap={config.CHUNK_OVERLAP})")

    vs = get_vectorstore()
    for i in range(0, len(chunks), 500):
        vs.add_documents(chunks[i:i + 500])
        print(f"  indexados {min(i + 500, len(chunks))}/{len(chunks)}")
    print(f"\nBase vectorial guardada en {config.DB_DIR}")


if __name__ == "__main__":
    main()
