from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.models import RagAnswer, RagSource, TradeDirection
from app.services import rag_service, llm_service

router = APIRouter(prefix="/rag", tags=["rag"])


class RagQueryRequest(BaseModel):
    query: str
    direction: TradeDirection


@router.post("/query", response_model=RagAnswer)
def query_rag(req: RagQueryRequest):
    if rag_service.collection_is_empty():
        return RagAnswer(
            grounded=False,
            answer=(
                "Depoda henüz doğrulanmış mevzuat/tarife verisi yüklenmemiş. "
                "Bu yüzden bu soruya cevap veremiyorum — uydurmak yerine boş bırakıyorum. "
                "Lütfen backend/app/data/tariff_docs klasörüne resmi belgeleri ekleyip "
                "ingest_service.py'yi çalıştırın, ya da bir gümrük müşavirine danışın."
            ),
            sources=[],
            confidence=0.0,
        )

    full_query = f"[{req.direction.value}] {req.query}"
    retrieved = rag_service.retrieve(full_query)
    matched = rag_service.filter_by_threshold(retrieved)

    if not matched:
        best_score = max((c.similarity for c in retrieved), default=0.0)
        return RagAnswer(
            grounded=False,
            answer=(
                "Bu soruya yeterli güvenilirlikte eşleşen bir kayıt bulamadım "
                f"(en yüksek eşleşme skoru: {best_score:.2f}). "
                "Yanlış bilgi vermemek için cevap üretmiyorum. "
                "Lütfen bir gümrük müşavirine danışın veya soruyu daha spesifik sorun."
            ),
            sources=[],
            confidence=best_score,
        )

    try:
        answer_text = llm_service.answer_grounded(req.query, matched)
    except Exception as e:
        raise HTTPException(502, f"Cevap üretimi başarısız: {e}")

    sources = [
        RagSource(
            doc_id=c.doc_id,
            doc_title=c.doc_title,
            chunk_text=c.chunk_text[:300] + ("..." if len(c.chunk_text) > 300 else ""),
            similarity=round(c.similarity, 3),
            page=c.page,
        )
        for c in matched
    ]

    return RagAnswer(
        grounded=True,
        answer=answer_text,
        sources=sources,
        confidence=round(max(c.similarity for c in matched), 3),
    )
