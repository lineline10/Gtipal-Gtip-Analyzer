from fastapi import APIRouter, HTTPException

from app.models import CurrencyConversionRequest, CurrencyConversionResponse
from app.services import currency_service

router = APIRouter(prefix="/currency", tags=["currency"])


@router.post("/convert", response_model=CurrencyConversionResponse)
async def convert_currency(req: CurrencyConversionRequest):
    try:
        return await currency_service.convert(req.amount, req.from_currency, req.to_currency)
    except Exception as e:
        raise HTTPException(502, f"Döviz kuru alınamadı: {e}")
