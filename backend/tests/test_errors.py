"""The shared error format, tested on a small app so the real one needs no test routes."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.errors import AppError, register_error_handlers


class Item(BaseModel):
    count: int


@pytest.fixture
def error_client():
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/conflict")
    def conflict():
        raise AppError(409, "slot_taken", "That slot is no longer available.")

    @app.get("/crash")
    def crash():
        raise RuntimeError("secret database detail")

    @app.post("/items")
    def items(item: Item):
        return item

    return TestClient(app, raise_server_exceptions=False)


def test_app_error_has_a_code_and_message(error_client):
    response = error_client.get("/conflict")

    assert response.status_code == 409
    assert response.json() == {
        "code": "slot_taken",
        "message": "That slot is no longer available.",
    }


def test_invalid_input_has_a_message_per_field_and_hides_the_value(error_client):
    response = error_client.post("/items", json={"count": "private-value"})

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert list(response.json()["fields"]) == ["count"]
    assert "private-value" not in response.text


def test_malformed_json_uses_the_shared_format(error_client):
    response = error_client.post(
        "/items", content="{oops", headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 422
    assert list(response.json()["fields"]) == ["body"]


def test_unknown_route_uses_the_shared_format(client):
    response = client.get("/nothing")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"
    assert response.json().keys() == {"code", "message"}


def test_unexpected_error_hides_the_details(error_client):
    response = error_client.get("/crash")

    assert response.status_code == 500
    assert response.json()["code"] == "server_error"
    assert "secret database detail" not in response.text
