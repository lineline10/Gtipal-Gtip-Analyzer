from anthropic import Anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings
from app.services.rag_service import RetrievedChunk

_client = Anthropic(api_key=settings.anthropic_api_key)


RAG_SYSTEM_PROMPT = """Sen Gtipal uygulamasinin gumruk/tarife asistanisin.

KURALLAR (kesinlikle uy):
1. SADECE sana asagida verilen "BAGLAM" icindeki bilgiyi kullanarak cevap ver.
2. Baglamda cevabi destekleyecek bilgi yoksa, ASLA tahmin etme veya genel
   bilginden cevap uydurma. Bunun yerine acikca "Bu konuda depomda dogrulanmis
   bir kayit bulamadim, lutfen bir gumruk musavirine danisin" de.
3. Tarife numarasi (GTIP), vergi orani, belge/sertifika adi gibi somut
   degerleri sadece baglamda birebir geciyorsa ver. Yuvarlama, tahmin,
   "genelde boyle olur" gibi ifadeler KULLANMA.
4. Her somut iddianin hangi belgeden geldigini belirt (belge adi).
5. Cevabinin sonunda her zaman su uyariyi ekle: "Bu bilgi otomatik
   sistemden gelmistir, resmi islem oncesi bir gumruk musaviri ile
   teyit edilmelidir."
6. Turkce ve profesyonel ama anlasilir bir dilde yaz.
"""


PRODUCT_QA_SYSTEM_PROMPT = """Sen Gtipal uygulamasinda kullaniciya urunuyle ilgili
GTIP siniflandirmasi icin gereken netlestirici sorulari soran bir asistansin.
Amac: malzeme, kullanim amaci, uretim yontemi, menseri gibi GTIP siniflandirmasini
etkileyen ozellikleri netlestirmek. Sorulari kisa, net ve Turkce sor.
Bu asamada tarife numarasi veya vergi orani SOYLEME - bu bilgi sadece RAG
dogrulamasindan sonra verilecek.
"""


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
def ask_clarifying_questions(product_description: str, previous_answers: list[str]) -> str:
    history_text = "\n".join(f"- {a}" for a in previous_answers) if previous_answers else "(henuz yok)"
    user_prompt = f"""Urun aciklamasi: {product_description}

Simdiye kadar alinan cevaplar:
{history_text}

GTIP siniflandirmasi icin hangi ek bilgiye ihtiyacin var? En fazla 3 net soru sor."""

    response = _client.messages.create(
        model=settings.claude_model,
        max_tokens=500,
        system=PRODUCT_QA_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return _extract_text(response)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
def answer_grounded(question: str, context_chunks: list[RetrievedChunk]) -> str:
    context_text = "\n\n---\n\n".join(
        f"[Belge: {c.doc_title}{f', sayfa {c.page}' if c.page else ''}]\n{c.chunk_text}"
        for c in context_chunks
    )

    user_prompt = f"""BAGLAM:
{context_text}

SORU: {question}

Yalnizca yukaridaki BAGLAM'a dayanarak cevap ver."""

    response = _client.messages.create(
        model=settings.claude_model,
        max_tokens=800,
        system=RAG_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return _extract_text(response)


def _extract_text(response) -> str:
    parts = [block.text for block in response.content if block.type == "text"]
    return "\n".join(parts).strip()
