from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class TradeDirection(str, Enum):
    TR_TO_EU = "TR-EU"
    EU_TO_TR = "EU-TR"


class ProductAnswer(BaseModel):
    question_id: str
    answer: str


class ProductProfile(BaseModel):
    """Kullanicinin fotograf + soru-cevap ile olusturdugu urun profili."""
    session_id: str
    image_ids: list[str] = Field(default_factory=list)
    answers: list[ProductAnswer] = Field(default_factory=list)
    direction: Optional[TradeDirection] = None
    free_text_description: Optional[str] = None


class ClarifyingQuestion(BaseModel):
    id: str
    text: str
    why: str  # neden soruluyor - kullaniciya seffaflik icin


class RagSource(BaseModel):
    doc_id: str
    doc_title: str
    chunk_text: str
    similarity: float
    page: Optional[int] = None


class RagAnswer(BaseModel):
    grounded: bool  # True: kaynakla dogrulanmis cevap, False: yetersiz veri
    answer: str
    sources: list[RagSource] = Field(default_factory=list)
    confidence: float = 0.0


class CurrencyConversionRequest(BaseModel):
    amount: float
    from_currency: str
    to_currency: str


class CurrencyConversionResponse(BaseModel):
    amount: float
    from_currency: str
    to_currency: str
    rate: float
    converted_amount: float
    as_of: str
