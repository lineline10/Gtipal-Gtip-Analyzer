"""
Coklu acidan cekilen urun fotograflarini isleyip netlestiren servis.

NOT: Gercek "capraz dogrulama ile netlestirme" (multi-view fusion,
super-resolution) production'da ozel bir gorsel model gerektirir
(ornegin bir vision-language model ile her karedeki urun ozelliklerini
cikarip birlestirmek). Burada calisan, genisletilebilir bir temel
kuruyoruz:
  - Her goruntu icin temel kalite kontrolu (bulaniklik, parlaklik)
  - En net kareyi/kareleri secme
  - Secilen goruntuleri Claude'un vision yetenegine gonderip
    urun ozelliklerini (malzeme, sekil, yazi/etiket, olasi kategori)
    metne cikarma

Boylece "capraz dogrulama" adimi = birden fazla acidan gelen goruntuyu
tek bir LLM cagrisinda birlikte degerlendirip tutarli bir urun tanimi
cikarmak seklinde gerceklesir.
"""

import base64
import io
from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image

from anthropic import Anthropic
from app.config import settings

_client = Anthropic(api_key=settings.anthropic_api_key)


@dataclass
class ImageQualityScore:
    filename: str
    sharpness: float  # Laplacian variance - yuksek = daha net
    brightness: float


def score_image_quality(image_bytes: bytes, filename: str) -> ImageQualityScore:
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return ImageQualityScore(filename=filename, sharpness=0.0, brightness=0.0)

    sharpness = cv2.Laplacian(img, cv2.CV_64F).var()
    brightness = float(np.mean(img))
    return ImageQualityScore(filename=filename, sharpness=float(sharpness), brightness=brightness)


def rank_images_by_quality(images: dict[str, bytes]) -> list[ImageQualityScore]:
    scores = [score_image_quality(data, name) for name, data in images.items()]
    return sorted(scores, key=lambda s: s.sharpness, reverse=True)


def _to_base64(image_bytes: bytes) -> tuple[str, str]:
    img = Image.open(io.BytesIO(image_bytes))
    media_type = f"image/{img.format.lower()}" if img.format else "image/jpeg"
    return base64.standard_b64encode(image_bytes).decode("utf-8"), media_type


def describe_product_from_images(images: dict[str, bytes], user_hint: str = "") -> str:
    """Birden fazla acidan gelen fotograflari tek bir Claude cagrisinda
    birlikte degerlendirip capraz dogrulanmis urun tanimi cikarir."""

    ranked = rank_images_by_quality(images)
    # En net ilk 4 goruntuyu kullan (maliyet/performans dengesi)
    top_images = ranked[:4]

    content = []
    for score in top_images:
        b64, media_type = _to_base64(images[score.filename])
        content.append({
            "type": "image",
            "source": {"type": "base64", "media_type": media_type, "data": b64},
        })

    instruction = f"""Bu, ayni urunun farkli acilardan cekilmis fotograflari.
Fotograflari capraz karsilastirarak (birbirini dogrulayarak) urunu tanimla:
- Urun ne olabilir (genel kategori)
- Gorunen malzeme(ler)
- Uzerinde yazi/etiket/marka var mi, varsa ne yaziyor
- Belirgin fiziksel ozellikler (renk, sekil, boyut tahmini, parcalar)
- GTIP siniflandirmasi icin onemli olabilecek detaylar

Kullanicinin verdigi ek bilgi: {user_hint or "(yok)"}

Emin olmadigin noktalari acikca "emin degilim" diye belirt, uydurma."""

    content.append({"type": "text", "text": instruction})

    response = _client.messages.create(
        model=settings.claude_model,
        max_tokens=700,
        messages=[{"role": "user", "content": content}],
    )
    return "\n".join(b.text for b in response.content if b.type == "text").strip()
