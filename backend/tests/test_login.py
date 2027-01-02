"""CB-4 Log in: POST /auth/login, login tokens and role checks."""

from datetime import datetime, timedelta

import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app import clock
from app.config import get_settings
from app.db import get_db
from app.dependencies import require_role
from app.errors import register_error_handlers
from app.models import User, UserRole
from app.security import create_token, hash_password

PASSWORD = "correct-horse-battery"
EMAILS = {UserRole.PATIENT: "asha@example.com", UserRole.STAFF: "staff@example.com"}
NOW = datetime(2030, 3, 15, 10, 0, tzinfo=clock.CLINIC_TZ)
INVALID_LOGIN = {"code": "invalid_login", "message": "Invalid email or password."}
NOT_LOGGED_IN = {"code": "not_logged_in", "message": "Please log in to continue."}
MARKERS = {UserRole.PATIENT: "patient-only-data", UserRole.STAFF: "staff-only-data"}


@pytest.fixture(scope="module")
def password_hash():
    # bcrypt is deliberately slow, so one hash serves every test.
    return hash_password(PASSWORD)


@pytest.fixture
def users(db, password_hash):
    created = {
        role: User(
            name="Test User", email=email, password_hash=password_hash, role=role
        )
        for role, email in EMAILS.items()
    }
    db.add_all(created.values())
    db.commit()
    return created


@pytest.fixture
def set_time(monkeypatch):
    def set_to(moment):
        monkeypatch.setattr(clock, "now", lambda: moment)

    set_to(NOW)
    return set_to


def returning(marker):
    return lambda: marker


@pytest.fixture
def protected(db):
    """A small app with one route per role, as no real endpoint is limited to one role yet."""
    app = FastAPI()
    register_error_handlers(app)
    app.dependency_overrides[get_db] = lambda: db

    for role, marker in MARKERS.items():
        app.get(f"/{role.value}", dependencies=[Depends(require_role(role))])(
            returning(marker)
        )

    return TestClient(app)


def login(client, email, password=PASSWORD):
    return client.post("/auth/login", json={"email": email, "password": password})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def secret():
    return get_settings().jwt_secret.get_secret_value()


def assert_not_logged_in(client, headers):
    for role, marker in MARKERS.items():
        response = client.get(f"/{role.value}", headers=headers)

        assert response.status_code == 401
        assert response.json() == NOT_LOGGED_IN
        assert marker not in response.text


# AC-1 Successful login


@pytest.mark.parametrize("role", list(UserRole), ids=lambda role: role.value)
@pytest.mark.parametrize(
    "typed",
    [str, str.upper, lambda email: f"  {email} "],
    ids=["as_stored", "other_case", "spaces"],
)
def test_cb4_ac1_correct_details_return_token_and_role(client, users, role, typed):
    response = login(client, typed(EMAILS[role]))

    assert response.status_code == 200
    assert response.json().keys() == {"token", "role"}
    assert response.json()["role"] == role.value
    claims = jwt.decode(
        response.json()["token"],
        secret(),
        algorithms=["HS256"],
        options={"verify_exp": False},
    )
    assert claims["sub"] == str(users[role].id)


def test_cb4_ac1_registered_patient_can_log_in(client):
    """Also completes CB-3 AC-1: "and I can log in"."""
    details = {"name": "Asha Rao", "email": "new@example.com", "password": PASSWORD}
    assert client.post("/auth/register", json=details).status_code == 201

    response = login(client, "new@example.com")

    assert response.status_code == 200
    assert response.json()["role"] == "patient"


def test_cb4_ac1_token_holds_only_user_id_and_60_minute_expiry(client, users, set_time):
    token = login(client, EMAILS[UserRole.PATIENT]).json()["token"]

    claims = jwt.decode(
        token, secret(), algorithms=["HS256"], options={"verify_exp": False}
    )

    assert claims == {
        "sub": str(users[UserRole.PATIENT].id),
        "exp": int((NOW + timedelta(minutes=60)).timestamp()),
    }


# AC-2 Wrong details


def test_cb4_ac2_unknown_email_and_wrong_password_get_the_same_answer(client, users):
    email = EMAILS[UserRole.PATIENT]
    responses = [
        login(client, "nobody@example.com"),
        login(client, email, "wrong-password"),
        login(client, email, "a" * 73),
        login(client, email, "é" * 37),
    ]

    for response in responses:
        assert response.status_code == 401
        assert response.json() == INVALID_LOGIN
    assert len({response.content for response in responses}) == 1


@pytest.mark.parametrize(
    ("email", "password", "fields"),
    [
        pytest.param("asha", PASSWORD, {"email"}, id="bad_email"),
        pytest.param("asha@example.com", "", {"password"}, id="blank_password"),
        pytest.param("asha@", "", {"email", "password"}, id="both"),
    ],
)
def test_cb4_ac2_invalid_input_has_a_message_per_field(client, email, password, fields):
    response = login(client, email, password)

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert response.json()["fields"].keys() == fields
    assert all(response.json()["fields"].values())
    assert PASSWORD not in response.text


def test_cb4_ac2_invalid_input_does_not_echo_the_password(client):
    # A password that fails validation itself: the wrong JSON type.
    response = client.post(
        "/auth/login",
        json={"email": "asha@example.com", "password": ["private-password"]},
    )

    assert response.status_code == 422
    assert response.json()["fields"].keys() == {"password"}
    assert "private-password" not in response.text


# AC-3 Wrong role


@pytest.mark.parametrize(
    ("user_role", "route_role"),
    [(UserRole.PATIENT, UserRole.STAFF), (UserRole.STAFF, UserRole.PATIENT)],
    ids=["patient_on_staff_route", "staff_on_patient_route"],
)
def test_cb4_ac3_wrong_role_is_forbidden_without_data(
    client, protected, users, user_role, route_role
):
    token = login(client, EMAILS[user_role]).json()["token"]

    response = protected.get(f"/{route_role.value}", headers=bearer(token))

    assert response.status_code == 403
    assert response.json() == {
        "code": "forbidden",
        "message": "You don't have permission to do this.",
    }
    assert MARKERS[route_role] not in response.text


@pytest.mark.parametrize("role", list(UserRole), ids=lambda role: role.value)
def test_cb4_ac3_right_role_gets_the_data(client, protected, users, role):
    token = login(client, EMAILS[role]).json()["token"]

    response = protected.get(f"/{role.value}", headers=bearer(token))

    assert response.status_code == 200
    assert response.json() == MARKERS[role]


# AC-4 Session ended


def claims_for(user):
    return {"sub": str(user.id), "exp": int((NOW + timedelta(minutes=60)).timestamp())}


@pytest.mark.parametrize(
    "make_headers",
    [
        pytest.param(lambda user: {}, id="no_header"),
        pytest.param(
            lambda user: {"Authorization": f"Basic {create_token(user.id)}"},
            id="not_bearer",
        ),
        pytest.param(lambda user: bearer("not-a-token"), id="garbage"),
        pytest.param(
            lambda user: bearer(
                jwt.encode(claims_for(user), "x" * 64, algorithm="HS256")
            ),
            id="other_secret",
        ),
        pytest.param(
            lambda user: bearer(jwt.encode(claims_for(user), None, algorithm="none")),
            id="unsigned_alg_none",
        ),
        pytest.param(
            lambda user: bearer(
                jwt.encode({"sub": str(user.id)}, secret(), algorithm="HS256")
            ),
            id="no_exp",
        ),
        pytest.param(
            lambda user: bearer(
                jwt.encode(claims_for(user) | {"exp": "soon"}, secret(), "HS256")
            ),
            id="exp_not_a_number",
        ),
        pytest.param(
            lambda user: bearer(
                jwt.encode(claims_for(user) | {"sub": "asha"}, secret(), "HS256")
            ),
            id="sub_not_a_number",
        ),
    ],
)
def test_cb4_ac4_missing_or_bad_token_asks_to_log_in(
    protected, users, set_time, make_headers
):
    assert_not_logged_in(protected, make_headers(users[UserRole.STAFF]))


def test_cb4_ac4_token_of_a_deleted_user_asks_to_log_in(protected, users, db):
    user = users[UserRole.STAFF]
    headers = bearer(create_token(user.id))
    assert protected.get("/staff", headers=headers).status_code == 200

    db.delete(user)
    db.commit()

    assert_not_logged_in(protected, headers)


def test_cb4_ac4_token_works_at_59_minutes(client, protected, users, set_time):
    token = login(client, EMAILS[UserRole.STAFF]).json()["token"]
    set_time(NOW + timedelta(minutes=59))

    response = protected.get("/staff", headers=bearer(token))

    assert response.status_code == 200


def test_cb4_ac4_token_is_refused_at_60_minutes(client, protected, users, set_time):
    token = login(client, EMAILS[UserRole.STAFF]).json()["token"]
    set_time(NOW + timedelta(minutes=60))

    assert_not_logged_in(protected, bearer(token))
