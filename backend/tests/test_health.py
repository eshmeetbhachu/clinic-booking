from app.config import get_settings


def test_health_says_the_api_is_running(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_cors_allows_only_the_frontend(client):
    frontend = get_settings().frontend_origin

    allowed = client.get("/health", headers={"Origin": frontend})
    refused = client.get("/health", headers={"Origin": "https://other.example"})

    assert allowed.headers["access-control-allow-origin"] == frontend
    assert "access-control-allow-origin" not in refused.headers
