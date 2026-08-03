from datetime import datetime, timezone

import httpx

from app.config import settings
from app.models import CurrencyConversionResponse

# exchangerate-api.com uyumlu ucretsiz endpoint (API key olmadan da
# sinirli/gecikmeli calisan acik bir yedek var: exchangerate.host)
_PRIMARY_URL = "https://v6.exchangerate-api.com/v6/{key}/pair/{frm}/{to}/{amount}"
_FALLBACK_URL = "https://api.exchangerate.host/convert"


async def convert(amount: float, from_currency: str, to_currency: str) -> CurrencyConversionResponse:
    from_currency = from_currency.upper()
    to_currency = to_currency.upper()

    async with httpx.AsyncClient(timeout=10) as client:
        if settings.exchange_rate_api_key:
            url = _PRIMARY_URL.format(
                key=settings.exchange_rate_api_key, frm=from_currency, to=to_currency, amount=amount
            )
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
            if data.get("result") == "success":
                return CurrencyConversionResponse(
                    amount=amount,
                    from_currency=from_currency,
                    to_currency=to_currency,
                    rate=data["conversion_rate"],
                    converted_amount=data["conversion_result"],
                    as_of=datetime.now(timezone.utc).isoformat(),
                )

        # yedek: key olmadan calisan ucretsiz servis
        resp = await client.get(
            _FALLBACK_URL, params={"from": from_currency, "to": to_currency, "amount": amount}
        )
        resp.raise_for_status()
        data = resp.json()
        rate = data["info"]["rate"]
        return CurrencyConversionResponse(
            amount=amount,
            from_currency=from_currency,
            to_currency=to_currency,
            rate=rate,
            converted_amount=data["result"],
            as_of=datetime.now(timezone.utc).isoformat(),
        )
