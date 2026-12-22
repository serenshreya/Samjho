from fastapi.testclient import TestClient

from app.main import create_app

client = TestClient(create_app())


def test_health_endpoint_and_security_headers() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["ai_provider"] == "gemini"
    assert payload["gemini_model"] == "gemini-3.5-flash-lite"
    assert payload["gemini_embed_model"] == "gemini-embedding-2"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "content-security-policy" in response.headers


def test_themes_endpoint_returns_defaults() -> None:
    response = client.get("/api/v1/themes")
    assert response.status_code == 200
    payload = response.json()
    assert payload["default"] == "hogwarts"
    assert "espresso-crema" in payload["core"]
    assert "latte" in payload["core"]
    assert "chat-style" in payload["core"]
