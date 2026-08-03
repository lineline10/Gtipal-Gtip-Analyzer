"""
Gumruk musavirligi yonlendirme + fuar/lojistik/konaklama/ucus yardimci
bilgi endpoint'i.

NOT: Gercek musavir/fuar/otel/ucus verisi bir partner API veya kendi
veritabanindan gelmeli - burada gercek isim/telefon/fiyat UYDURULMAZ.
Bu router, bu verilerin baglanacagi noktayi (contract) tanimlar.
Prod'a gecerken:
  - Musavir listesi -> gercek, onayli bir musavir veritabanina baglanmali
  - Fuar bilgisi -> resmi fuar takvimi API'sine (ornek: UFI, TIM, ITE)
  - Ucus/otel -> Amadeus, Skyscanner, Booking.com gibi bir partner API'ye
"""

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/directory", tags=["directory"])


class ConsultantRequest(BaseModel):
    product_category: str | None = None
    region: str | None = None


@router.post("/consultants")
def find_consultants(req: ConsultantRequest):
    return {
        "status": "not_configured",
        "message": (
            "Gümrük müşaviri veritabanı henüz bağlanmadı. Gerçek, onaylı "
            "müşavir bilgisi (isim, iletişim, uzmanlık alanı) olmadan liste "
            "üretilmez. Bu uç nokta, gerçek bir müşavir veritabanı veya "
            "partner API bağlandığında otomatik doldurulacaktır."
        ),
        "integration_point": "app/services/consultant_service.py (oluşturulacak)",
    }


class FairSearchRequest(BaseModel):
    industry: str
    country: str | None = None


@router.post("/fairs")
def find_fairs(req: FairSearchRequest):
    return {
        "status": "not_configured",
        "message": (
            "Fuar takvimi kaynağı henüz bağlanmadı. Gerçek fuar tarihi/yeri "
            "uydurulmaz. Resmi bir fuar takvimi API'sine bağlanınca bu uç "
            "nokta aktif olacaktır."
        ),
        "integration_point": "app/services/fair_service.py (oluşturulacak)",
    }


class TravelPlanRequest(BaseModel):
    destination_city: str
    check_in: str
    check_out: str


@router.post("/travel")
def plan_travel(req: TravelPlanRequest):
    return {
        "status": "not_configured",
        "message": (
            "Uçuş/otel arama için bir seyahat partner API'si (örn. Amadeus, "
            "Skyscanner) henüz bağlanmadı. Bağlandığında bu uç nokta gerçek "
            "fiyat ve müsaitlik döndürecektir."
        ),
        "integration_point": "app/services/travel_service.py (oluşturulacak)",
    }
