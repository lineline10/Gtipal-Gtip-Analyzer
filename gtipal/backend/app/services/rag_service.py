"""
Gtipal RAG servisi.

Tasarim ilkesi (kritik):
  Bu sistem gumruk tarifesi, vergi orani ve mevzuat gibi hukuki sonucu olan
  bilgi veriyor. Bu yuzden LLM'in "bilgiyi hatirlamasina" asla izin vermiyoruz.
  Akis her zaman soyle isler:

    1. Kullanici sorusu -> vektor veritabaninda anlamsal arama
    2. Bulunan parcalarin benzerlik skoru RAG_MIN_SIMILARITY esiginin
       ALTINDAYSA -> LLM'e hic gitmeden "yeterli veri yok" donulur.
    3. Esigin USTUNDEYSE -> LLM'e SADECE bulunan parcalar baglam olarak
       verilir ve "yalnizca asagidaki metne dayanarak cevap ver, metinde
       olmayan hicbir sey uydurma" talimati zorunlu kilinir.
    4. LLM cevabinda kullandigi kaynaklar (doc_id + chunk) ayri ayri
       kullaniciya gosterilir; boylece iddia dogrulanabilir.

  Bu, %100 halusinasyon-sifir garantisi VERMEZ (hicbir LLM sistemi veremez),
  ama halusinasyon riskini mimari olarak en aza indirir. Bu urunun hukuki
  hassasiyeti nedeniyle, nihai karar her zaman bir gumruk musaviri
  onayindan gecmelidir - uygulama bunu her cevapta hatirlatir.
"""

import os
import uuid
from dataclasses import dataclass

import chromadb
from chromadb.utils import embedding_functions

from app.config import settings


COLLECTION_NAME = "gtipal_mevzuat"

_client = chromadb.PersistentClient(path=settings.vectorstore_dir)

# Cok dilli (TR/EN dahil) calisan hafif bir embedding modeli.
_embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2"
)

_collection = _client.get_or_create_collection(
    name=COLLECTION_NAME,
    embedding_function=_embedding_fn,
    metadata={"hnsw:space": "cosine"},
)


@dataclass
class RetrievedChunk:
    doc_id: str
    doc_title: str
    chunk_text: str
    similarity: float
    page: int | None = None


def collection_is_empty() -> bool:
    return _collection.count() == 0


def add_document_chunks(doc_id: str, doc_title: str, chunks: list[str], pages: list[int | None] | None = None) -> None:
    """Onceden parcalanmis mevzuat/tarife metnini vektor veritabanina ekler."""
    if not chunks:
        return
    ids = [f"{doc_id}::{uuid.uuid4().hex[:8]}" for _ in chunks]
    metadatas = [
        {
            "doc_id": doc_id,
            "doc_title": doc_title,
            "page": (pages[i] if pages and i < len(pages) else -1),
        }
        for i in range(len(chunks))
    ]
    _collection.add(ids=ids, documents=chunks, metadatas=metadatas)


def retrieve(query: str, top_k: int | None = None) -> list[RetrievedChunk]:
    if collection_is_empty():
        return []

    k = top_k or settings.rag_top_k
    result = _collection.query(query_texts=[query], n_results=k)

    chunks: list[RetrievedChunk] = []
    docs = result.get("documents", [[]])[0]
    metas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]

    for doc_text, meta, distance in zip(docs, metas, distances):
        # chroma cosine distance -> similarity donusumu
        similarity = 1 - distance
        chunks.append(
            RetrievedChunk(
                doc_id=meta.get("doc_id", "unknown"),
                doc_title=meta.get("doc_title", "Bilinmeyen belge"),
                chunk_text=doc_text,
                similarity=similarity,
                page=meta.get("page") if meta.get("page", -1) != -1 else None,
            )
        )
    return chunks


def filter_by_threshold(chunks: list[RetrievedChunk], min_similarity: float | None = None) -> list[RetrievedChunk]:
    threshold = min_similarity if min_similarity is not None else settings.rag_min_similarity
    return [c for c in chunks if c.similarity >= threshold]
