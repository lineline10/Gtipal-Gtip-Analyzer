from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.llm_service import ask_clarifying_questions

router = APIRouter(prefix="/qa", tags=["qa"])


class QARequest(BaseModel):
    product_description: str
    previous_answers: list[str] = []


@router.post("/clarify")
def clarify(req: QARequest):
    try:
        questions = ask_clarifying_questions(req.product_description, req.previous_answers)
    except Exception as e:
        raise HTTPException(502, f"Soru üretimi başarısız: {e}")
    return {"questions": questions}
