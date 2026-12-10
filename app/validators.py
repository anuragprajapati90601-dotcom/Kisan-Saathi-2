"""Input validation for uploaded images and form fields."""
from dataclasses import dataclass

from fastapi import HTTPException

from app.config import MAX_UPLOAD_BYTES, SUPPORTED_LANGUAGES

# File signature (magic bytes) -> media type. We trust content, not the filename.
_SIGNATURES = (
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
)


@dataclass(frozen=True)
class ValidImage:
    data: bytes
    media_type: str


def detect_media_type(data: bytes) -> str | None:
    """Return the image media type from magic bytes, or None if unsupported."""
    for signature, media_type in _SIGNATURES:
        if data.startswith(signature):
            return media_type
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def validate_image(data: bytes) -> ValidImage:
    """Check size and real file type. Raises HTTPException on bad input."""
    if not data:
        raise HTTPException(status_code=400, detail="Empty file uploaded.")
    if len(data) > MAX_UPLOAD_BYTES:
        limit_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
        raise HTTPException(status_code=413, detail=f"Image too large (max {limit_mb} MB).")
    media_type = detect_media_type(data)
    if media_type is None:
        raise HTTPException(status_code=415, detail="Only JPG, PNG or WEBP images are allowed.")
    return ValidImage(data=data, media_type=media_type)


def validate_language(language: str) -> str:
    """Return a display language name, falling back to Hindi."""
    return SUPPORTED_LANGUAGES.get(language.strip().lower(), "Hindi")


def sanitize_text(value: str, max_length: int = 60) -> str:
    """Keep only letters, digits, spaces and basic punctuation."""
    cleaned = "".join(ch for ch in value if ch.isalnum() or ch in " -.,'")
    return cleaned.strip()[:max_length]
