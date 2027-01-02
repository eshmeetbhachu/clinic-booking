"""CB-5 See doctors: GET /doctors.

AC-3 (load failure and retry) is page behaviour, checked in the browser.
"""

from datetime import timedelta

import pytest

from app.models import Doctor, UserRole
from tests.helpers import NOT_LOGGED_IN, NOW, headers_for

# Every test here runs at NOW.
pytestmark = pytest.mark.usefixtures("set_time")


def add_doctors(db, *doctors):
    """Add (name, specialisation) pairs one at a time, so ids follow this order."""
    added = []
    for name, specialisation in doctors:
        doctor = Doctor(name=name, specialisation=specialisation)
        db.add(doctor)
        db.commit()
        added.append(doctor)
    return added


def as_json(doctor):
    return {
        "id": doctor.id,
        "name": doctor.name,
        "specialisation": doctor.specialisation,
    }


# AC-1 Doctor list


@pytest.mark.parametrize("role", list(UserRole), ids=lambda role: role.value)
def test_cb5_ac1_every_doctor_is_listed_by_name(client, db, role):
    # Staff use the same endpoint (API table in the design).
    mehta, bose, khan = add_doctors(
        db,
        ("Dr. Mehta", "Dermatology"),
        ("Dr. Bose", "Paediatrics"),
        ("Dr. Khan", "General Medicine"),
    )

    response = client.get("/doctors", headers=headers_for(db, role))

    assert response.status_code == 200
    assert response.json() == [as_json(doctor) for doctor in (bose, khan, mehta)]


def test_cb5_ac1_doctors_with_the_same_name_are_ordered_by_id(client, db):
    first, second = add_doctors(
        db, ("Dr. Rao", "Dermatology"), ("Dr. Rao", "Cardiology")
    )
    # Updating the first row moves it after the second in the table, so that
    # only an explicit ordering by id can still put it first.
    first.specialisation = "Neurology"
    db.commit()

    response = client.get("/doctors", headers=headers_for(db, UserRole.PATIENT))

    assert response.status_code == 200
    assert response.json() == [as_json(first), as_json(second)]


@pytest.mark.parametrize("token", ["missing", "expired"])
def test_cb5_ac1_doctors_are_hidden_without_a_valid_login(client, db, set_time, token):
    add_doctors(db, ("Dr. Mehta", "Dermatology"))
    headers = headers_for(db, UserRole.PATIENT)
    if token == "missing":
        headers = {}
    else:
        set_time(NOW + timedelta(minutes=60))

    response = client.get("/doctors", headers=headers)

    assert response.status_code == 401
    assert response.json() == NOT_LOGGED_IN


# AC-2 Empty list


def test_cb5_ac2_no_doctors_gives_an_empty_list(client, db):
    response = client.get("/doctors", headers=headers_for(db, UserRole.PATIENT))

    assert response.status_code == 200
    assert response.json() == []
