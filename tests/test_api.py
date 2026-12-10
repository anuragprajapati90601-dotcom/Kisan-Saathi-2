from fastapi.testclient import TestClient

from app import main
from app.rate_limit import _hits

client = TestClient(main.app)
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20
FAKE_DIAGNOSIS = {
    "crop": "Wheat", "problem": "Rust", "confidence": "High",
    "treatment_steps": ["Spray"], "organic_option": "Neem", "warning": "Read label",
}


def setup_function():
    _hits.clear()


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_analyze_success(monkeypatch):
    monkeypatch.setattr(main, "diagnose_crop", lambda image, lang: FAKE_DIAGNOSIS)
    response = client.post("/api/analyze", files={"image": ("a.png", PNG, "image/png")})
    body = response.json()
    assert response.status_code == 200
    assert body["diagnosis"]["crop"] == "Wheat"
    assert body["mandi"]["advice"]["best_market"] == "Karnal"


def test_analyze_rejects_non_image():
    response = client.post("/api/analyze", files={"image": ("a.png", b"hello", "image/png")})
    assert response.status_code == 415


def test_rate_limit_blocks_spam(monkeypatch):
    monkeypatch.setattr("app.rate_limit.RATE_LIMIT_PER_MINUTE", 2)
    monkeypatch.setattr(main, "diagnose_crop", lambda image, lang: FAKE_DIAGNOSIS)
    codes = [client.post("/api/analyze", files={"image": ("a.png", PNG, "image/png")}).status_code
             for _ in range(3)]
    assert codes == [200, 200, 429]


def test_security_headers_present():
    assert client.get("/health").headers["X-Content-Type-Options"] == "nosniff"
