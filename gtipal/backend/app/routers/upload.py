import os
import uuid

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.services.image_service import describe_product_from_images

router = APIRouter(prefix="/upload", tags=["upload"])

UPLOAD_DIR = "app/data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

MAX_FILE_SIZE_MB = 15
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}


@router.post("/product-images")
async def upload_product_images(
    session_id: str = Form(...),
    hint: str = Form(""),
    files: list[UploadFile] = File(...),
):
    if not files:
        raise HTTPException(400, "En az bir fotograf yuklenmeli.")
    if len(files) > 6:
        raise HTTPException(400, "En fazla 6 fotograf yuklenebilir.")

    images: dict[str, bytes] = {}
    for f in files:
        if f.content_type not in ALLOWED_CONTENT_TYPES:
            raise HTTPException(400, f"Desteklenmeyen dosya turu: {f.content_type}")

        data = await f.read()
        if len(data) > MAX_FILE_SIZE_MB * 1024 * 1024:
            raise HTTPException(400, f"{f.filename} çok büyük (maks {MAX_FILE_SIZE_MB}MB).")

        safe_name = f"{session_id}_{uuid.uuid4().hex[:8]}_{f.filename}"
        path = os.path.join(UPLOAD_DIR, safe_name)
        with open(path, "wb") as out:
            out.write(data)

        images[safe_name] = data

    try:
        description = describe_product_from_images(images, user_hint=hint)
    except Exception as e:
        raise HTTPException(502, f"Görüntü analizi başarısız oldu: {e}")

    return {
        "session_id": session_id,
        "uploaded_files": list(images.keys()),
        "product_description": description,
    }
