"""CB-7 See upcoming appointments: GET /appointments/mine.

AC-3's message and link to book are shown by the frontend, so here only the empty
list behind them is checked.
"""

from datetime import timedelta

import pytest
from sqlalchemy import event

from app.models import AppointmentStatus, UserRole
from tests.helpers import (
    FORBIDDEN,
    MONDAY,
    NOT_LOGGED_IN,
    NOW,
    TODAY,
    add_appointment,
    add_doctor,
    at,
    create_user,
    headers_for,
    headers_of,
)

pytestmark = pytest.mark.usefixtures("set_time")

SLOT = at(MONDAY, 9, 30)
NEXT_SLOT = NOW + timedelta(minutes=30)


@pytest.fixture
def patient(db):
    return create_user(db, "asha@example.com")


@pytest.fixture
def other(db):
    return create_user(db, "ravi@example.com")


@pytest.fixture
def doctor(db):
    return add_doctor(db)


def mine(client, db, headers, **params):
    # Forget loaded rows, as a real request would start without them.
    db.expire_all()
    return client.get("/appointments/mine", headers=headers, params=params)


def listed_ids(client, db, user, **params):
    response = mine(client, db, headers_of(user), **params)
    assert response.status_code == 200
    return [item["id"] for item in response.json()]


def item(appointment, doctor, start_time):
    return {
        "id": appointment.id,
        "start_time": start_time,
        "doctor": {
            "id": doctor.id,
            "name": doctor.name,
            "specialisation": doctor.specialisation,
        },
    }


# AC-1 Upcoming list


def test_cb7_ac1_soonest_first_with_doctor_and_clinic_time(client, db, patient):
    mehta = add_doctor(db)
    bose = add_doctor(db, name="Dr. Bose")
    bose.specialisation = "Cardiology"
    db.commit()
    later = add_appointment(db, patient, mehta, at(MONDAY + timedelta(days=1), 9))
    soonest = add_appointment(db, patient, bose, at(TODAY, 15))
    middle = add_appointment(db, patient, mehta, SLOT)

    response = mine(client, db, headers_of(patient))

    assert response.status_code == 200
    assert response.json() == [
        item(soonest, bose, "2030-03-15T15:00:00+05:30"),
        item(middle, mehta, "2030-03-18T09:30:00+05:30"),
        item(later, mehta, "2030-03-19T09:00:00+05:30"),
    ]


def test_cb7_ac1_booked_appointment_appears_in_the_list(client, db, patient, doctor):
    """Completes CB-6 AC-1: a booking "appears in my upcoming appointments"."""
    headers = headers_of(patient)
    booked = client.post(
        "/appointments",
        json={"doctor_id": doctor.id, "start_time": SLOT.isoformat()},
        headers=headers,
    )
    assert booked.status_code == 201

    response = mine(client, db, headers)

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": booked.json()["id"],
            "start_time": "2030-03-18T09:30:00+05:30",
            "doctor": {
                "id": doctor.id,
                "name": "Dr. Mehta",
                "specialisation": "Dermatology",
            },
        }
    ]


# AC-2 Excluded appointments


@pytest.mark.parametrize(
    ("start", "status"),
    [
        pytest.param(SLOT, AppointmentStatus.CANCELLED, id="cancelled"),
        pytest.param(SLOT, AppointmentStatus.COMPLETED, id="completed"),
        pytest.param(SLOT, AppointmentStatus.NO_SHOW, id="no_show"),
        pytest.param(
            NOW - timedelta(minutes=30), AppointmentStatus.BOOKED, id="past_booked"
        ),
        pytest.param(
            at(TODAY - timedelta(days=1), 10),
            AppointmentStatus.BOOKED,
            id="yesterday_booked",
        ),
        pytest.param(NOW, AppointmentStatus.BOOKED, id="starting_now"),
    ],
)
def test_cb7_ac2_excluded_appointment_is_not_shown(
    client, db, patient, doctor, start, status
):
    add_appointment(db, patient, doctor, start, status)
    upcoming = add_appointment(db, patient, doctor, at(MONDAY, 10))

    assert listed_ids(client, db, patient) == [upcoming.id]


def test_cb7_ac2_next_slot_after_now_is_shown(client, db, patient, doctor):
    appointment = add_appointment(db, patient, doctor, NEXT_SLOT)

    assert listed_ids(client, db, patient) == [appointment.id]


def test_cb7_ac2_appointment_leaves_the_list_at_its_start_time(
    client, db, set_time, patient, doctor
):
    appointment = add_appointment(db, patient, doctor, NEXT_SLOT)

    set_time(NEXT_SLOT - timedelta(seconds=1))
    assert listed_ids(client, db, patient) == [appointment.id]

    set_time(NEXT_SLOT)
    assert listed_ids(client, db, patient) == []


# AC-3 No appointments


def test_cb7_ac3_no_appointments_gives_an_empty_list(client, db, patient):
    response = mine(client, db, headers_of(patient))

    assert response.status_code == 200
    assert response.json() == []


# AC-4 Only my own


def test_cb7_ac4_browsers_are_told_not_to_store_the_list(client, db, patient):
    # On a shared computer, a stored list could be shown to the next patient.
    response = mine(client, db, headers_of(patient))

    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("ask_for_other", [False, True], ids=["plain", "patient_id"])
@pytest.mark.parametrize("have_my_own", [False, True], ids=["none_of_mine", "mine"])
def test_cb7_ac4_other_patients_appointments_are_never_shown(
    client, db, patient, other, doctor, have_my_own, ask_for_other
):
    add_appointment(db, other, doctor, SLOT)
    expected = []
    if have_my_own:
        expected = [add_appointment(db, patient, doctor, at(MONDAY, 10)).id]
    params = {"patient_id": other.id} if ask_for_other else {}

    assert listed_ids(client, db, patient, **params) == expected


# Access: only a logged-in patient gets a list


def test_cb7_ac4_not_logged_in_gets_no_appointments(client, db, patient, doctor):
    add_appointment(db, patient, doctor, SLOT)

    response = mine(client, db, {})

    assert response.status_code == 401
    assert response.json() == NOT_LOGGED_IN


def test_cb7_ac4_staff_get_no_appointments(client, db, patient, doctor):
    add_appointment(db, patient, doctor, SLOT)

    response = mine(client, db, headers_for(db, UserRole.STAFF))

    assert response.status_code == 403
    assert response.json() == FORBIDDEN


# The list is loaded without a query per doctor


def test_cb7_ac1_query_count_does_not_grow_with_the_list(client, db, patient):
    def count_statements(expected_items):
        headers = headers_of(patient)
        statements = []

        def record(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)

        connection = db.get_bind()
        event.listen(connection, "before_cursor_execute", record)
        try:
            response = mine(client, db, headers)
        finally:
            event.remove(connection, "before_cursor_execute", record)

        assert response.status_code == 200
        assert len(response.json()) == expected_items
        assert statements  # otherwise the listener saw nothing
        return len(statements)

    add_appointment(db, patient, add_doctor(db), SLOT)
    for_one = count_statements(1)

    for days in (1, 2, 3):
        another = add_doctor(db, name=f"Dr. {days}")
        add_appointment(db, patient, another, SLOT + timedelta(days=days))

    assert count_statements(4) == for_one
