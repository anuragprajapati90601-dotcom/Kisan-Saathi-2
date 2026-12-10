import pytest
from fastapi import HTTPException

from app.validators import sanitize_text, validate_image, validate_language

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20
JPG = b"\xff\xd8\xff" + b"0" * 20


def test_accepts_png_and_jpeg():
    assert validate_image(PNG).media_type == "image/png"
    assert validate_image(JPG).media_type == "image/jpeg"


def test_rejects_empty_file():
    with pytest.raises(HTTPException) as exc:
        validate_image(b"")
    assert exc.value.status_code == 400


def test_rejects_non_image_even_if_named_jpg():
    with pytest.raises(HTTPException) as exc:
        validate_image(b"<script>alert(1)</script>")
    assert exc.value.status_code == 415


def test_rejects_oversized_file(monkeypatch):
    monkeypatch.setattr("app.validators.MAX_UPLOAD_BYTES", 10)
    with pytest.raises(HTTPException) as exc:
        validate_image(PNG)
    assert exc.value.status_code == 413


def test_language_falls_back_to_hindi():
    assert validate_language("TAMIL") == "Tamil"
    assert validate_language("klingon") == "Hindi"


def test_sanitize_text_strips_symbols():
    assert sanitize_text("Punjab<script>") == "Punjabscript"
