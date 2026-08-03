"""
app/data/tariff_docs/ klasorune konan resmi mevzuat/tarife belgelerini
okuyup RAG vektor veritabanina yukler.

Desteklenen formatlar: .pdf, .txt, .md

Kullanim (Codespaces terminalinde):
    cd backend
    source .venv/bin/activate
    python -m app.services.ingest_service
"""

import os
from pypdf import PdfReader

from app.config import settings
from app.services.rag_service import add_document_chunks


CHUNK_SIZE = 800
CHUNK_OVERLAP = 120


def _chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    text = " ".join(text.split())
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunks.append(text[start:end])
        start = end - overlap
    return chunks


def _read_pdf(path: str) -> list[tuple[str, int]]:
    """Returns list of (chunk_text, page_number)."""
    reader = PdfReader(path)
    out = []
    for page_num, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""
        for chunk in _chunk_text(page_text):
            out.append((chunk, page_num))
    return out


def _read_text_file(path: str) -> list[tuple[str, int | None]]:
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    return [(c, None) for c in _chunk_text(content)]


def ingest_all() -> int:
    """tariff_docs klasorundeki tum dosyalari isler. Toplam eklenen parca sayisini dondurur."""
    docs_dir = settings.tariff_docs_dir
    if not os.path.isdir(docs_dir):
        print(f"Uyari: {docs_dir} bulunamadi.")
        return 0

    total_chunks = 0
    for filename in os.listdir(docs_dir):
        path = os.path.join(docs_dir, filename)
        if not os.path.isfile(path):
            continue

        doc_id = filename
        doc_title = os.path.splitext(filename)[0]

        if filename.lower().endswith(".pdf"):
            pairs = _read_pdf(path)
        elif filename.lower().endswith((".txt", ".md")):
            pairs = _read_text_file(path)
        else:
            print(f"Atlaniyor (desteklenmeyen format): {filename}")
            continue

        if not pairs:
            print(f"Uyari: {filename} icinden metin cikarilamadi.")
            continue

        chunks = [p[0] for p in pairs]
        pages = [p[1] for p in pairs]
        add_document_chunks(doc_id=doc_id, doc_title=doc_title, chunks=chunks, pages=pages)
        total_chunks += len(chunks)
        print(f"Yuklendi: {filename} -> {len(chunks)} parca")

    print(f"\nToplam: {total_chunks} parca vektor veritabanina eklendi.")
    return total_chunks


if __name__ == "__main__":
    ingest_all()
