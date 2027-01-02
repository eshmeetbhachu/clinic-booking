"""CB-3 Create an account: POST /auth/register."""

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import bcrypt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.main import app
from app.models import User, UserRole

PASSWORD = "correct-horse-battery"
TAKEN = {"code": "email_taken", "message": "This email is already registered."}


def details(**changes):
    return {"name": "Asha Rao", "email": "asha@example.com", "password": PASSWORD} | (
        changes
    )


def register(client, **changes):
    return client.post("/auth/register", json=details(**changes))


def users(db):
    return db.scalars(select(User)).all()


def password_matches(password, user):
    return bcrypt.checkpw(password.encode(), user.password_hash.encode())


def test_cb3_ac1_creates_patient_with_hashed_password(client, db):
    response = register(client)

    assert response.status_code == 201
    [user] = users(db)
    assert response.json() == {
        "id": user.id,
        "name": "Asha Rao",
        "email": "asha@example.com",
    }
    assert (user.name, user.email) == ("Asha Rao", "asha@example.com")
    assert user.role is UserRole.PATIENT
    assert user.password_hash != PASSWORD
    assert password_matches(PASSWORD, user)


@pytest.mark.parametrize(
    "password",
    ["a1b2c3d4", "a" * 72, "é" * 36],
    ids=["8_characters", "72_bytes", "72_bytes_multibyte"],
)
def test_cb3_ac1_password_at_the_limit_is_accepted(client, db, password):
    response = register(client, password=password)

    assert response.status_code == 201
    [user] = users(db)
    assert password_matches(password, user)


@pytest.mark.parametrize(
    "email", ["asha@example.com", "ASHA@Example.COM"], ids=["same", "other_case"]
)
def test_cb3_ac2_email_already_registered(client, db, email):
    assert register(client).status_code == 201
    [first] = users(db)
    before = (first.id, first.name, first.email, first.password_hash, first.role)

    response = register(
        client, name="Someone Else", email=email, password="another-password"
    )

    assert response.status_code == 409
    assert response.json() == TAKEN
    db.expire_all()
    [user] = users(db)
    assert (user.id, user.name, user.email, user.password_hash, user.role) == before


@pytest.mark.parametrize(
    ("first", "second"),
    [
        pytest.param("asha@example.com", "  asha@example.com ", id="spaces"),
        pytest.param("jos\u00e9@example.com", "jose\u0301@example.com", id="unicode"),
    ],
)
def test_cb3_ac2_same_email_typed_differently(client, db, first, second):
    assert register(client, email=first).status_code == 201

    response = register(client, email=second)

    assert response.status_code == 409
    assert len(users(db)) == 1


def test_cb3_ac2_simultaneous_registrations_create_one_account(engine):
    emails = ["cb3.race@example.com", "CB3.Race@Example.com"]
    # Releases both inserts together, so neither request finishes before the other starts.
    barrier = Barrier(len(emails), timeout=10)

    class RacingSession(Session):
        def scalar(self, *args, **kwargs):
            barrier.wait()
            return super().scalar(*args, **kwargs)

    def own_session():
        with RacingSession(engine) as session:
            yield session

    same_email = func.lower(User.email) == emails[0]
    previous = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = own_session
    try:
        with ThreadPoolExecutor(max_workers=len(emails)) as pool:
            responses = list(
                pool.map(lambda email: register(TestClient(app), email=email), emails)
            )

        assert sorted(r.status_code for r in responses) == [201, 409]
        assert next(r for r in responses if r.status_code == 409).json() == TAKEN
        with Session(engine) as session:
            assert len(session.scalars(select(User).where(same_email)).all()) == 1
    finally:
        if previous:
            app.dependency_overrides[get_db] = previous
        else:
            app.dependency_overrides.pop(get_db, None)
        with Session(engine) as session:
            session.execute(delete(User).where(same_email))
            session.commit()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        pytest.param("name", "", id="blank_name"),
        pytest.param("name", " \t\n ", id="whitespace_name"),
        pytest.param("name", "Asha\x00Rao", id="nul_in_name"),
        pytest.param("email", "", id="empty_email"),
        pytest.param("email", "asha", id="no_at_sign"),
        pytest.param("email", "asha@", id="no_domain"),
        pytest.param("email", "@example.com", id="no_local_part"),
        pytest.param("email", "asha@example", id="no_dot_in_domain"),
        pytest.param("email", "asha rao@example.com", id="space_in_email"),
        pytest.param("email", "asha@@example.com", id="two_at_signs"),
        pytest.param("password", "short77", id="7_characters"),
        pytest.param("password", "z" * 73, id="73_bytes"),
        pytest.param("password", "é" * 37, id="37_characters_74_bytes"),
    ],
)
def test_cb3_ac3_invalid_field_is_rejected(client, db, field, value):
    body = details(**{field: value})

    response = client.post("/auth/register", json=body)

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert list(response.json()["fields"]) == [field]
    assert response.json()["fields"][field]
    assert body["password"] not in response.text
    assert users(db) == []


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        (
            "name",
            "Asha\ud800",
            "Your name contains a character that is not allowed.",
        ),
        (
            "password",
            "password1\ud800",
            "Password contains a character that is not allowed.",
        ),
        (
            "password",
            "password1\x00",
            "Password contains a character that is not allowed.",
        ),
    ],
    ids=["name_surrogate", "password_surrogate", "password_nul"],
)
def test_cb3_ac3_unusable_character_has_a_plain_message(
    client, db, field, value, message
):
    # json.dumps escapes the character, as a direct API call could.
    response = client.post(
        "/auth/register",
        content=json.dumps(details(**{field: value})),
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert response.json()["fields"] == {field: message}
    assert users(db) == []


def test_cb3_ac3_each_invalid_field_has_a_message(client, db):
    response = register(client, name=" ", email="not-an-email", password="short77")

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    fields = response.json()["fields"]
    assert fields.keys() == {"name", "email", "password"}
    assert all(fields.values())
    assert "short77" not in response.text
    assert users(db) == []


def test_cb3_ac4_staff_role_in_request_is_ignored(client, db):
    response = register(client, role="staff")

    assert response.status_code == 201
    assert response.json().keys() == {"id", "name", "email"}
    [user] = users(db)
    assert user.role is UserRole.PATIENT
