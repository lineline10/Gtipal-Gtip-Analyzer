import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.routers import upload, qa, rag, currency, services_directory

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("gtipal")

app = FastAPI(
    title="Gtipal API",
    description="TR-EU / EU-TR gümrük ve dış ticaret asistanı",
    version="0.1.0",
)

origins = ["*"] if settings.cors_origins.strip() == "*" else [
    o.strip() for o in settings.cors_origins.split(",")
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Beklenmeyen hata: %s %s", request.method, request.url)
    return JSONResponse(
        status_code=500,
        content={"detail": "Sunucuda beklenmeyen bir hata oluştu. Lütfen tekrar deneyin."},
    )


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(upload.router)
app.include_router(qa.router)
app.include_router(rag.router)
app.include_router(currency.router)
app.include_router(services_directory.router)
