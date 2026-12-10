"""Kisan Saathi - FastAPI entry point."""
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.ai_service import AIServiceError, diagnose_crop
from app.config import MAX_UPLOAD_BYTES
from app.mandi_service import build_sell_advice, get_prices
from app.rate_limit import rate_limit
from app.validators import sanitize_text, validate_image, validate_language

logging.basicConfig(level=logging.INFO)
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(title="Kisan Saathi", docs_url=None, redoc_url=None)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' blob: data:; style-src 'self'; script-src 'self'"
    )
    return response


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/analyze", dependencies=[Depends(rate_limit)])
async def analyze(
    image: UploadFile = File(...),
    language: str = Form("hindi"),
    state: str = Form(""),
) -> dict:
    """Diagnose a crop photo and suggest where to sell the crop."""
    raw = await image.read(MAX_UPLOAD_BYTES + 1)  # read one extra byte to detect oversize
    valid_image = validate_image(raw)
    language_name = validate_language(language)
    clean_state = sanitize_text(state)

    try:
        diagnosis = diagnose_crop(valid_image, language_name)
    except AIServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    prices, source = get_prices(sanitize_text(str(diagnosis["crop"])), clean_state)
    return {
        "diagnosis": diagnosis,
        "mandi": {"source": source, "advice": build_sell_advice(prices)},
        "disclaimer": "This is AI guidance, not a final diagnosis. Consult your local KVK for serious cases.",
    }


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
