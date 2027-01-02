"""CB-6 Book an appointment: POST /appointments.

AC-1's "appears in my upcoming appointments" needs CB-7's endpoint, so here it is
checked only as a booked row for the patient. AC-7 is in test_slots.py.
"""

import time as time_module
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, time, timedelta
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.main import app
from app.models import (
    Appointment,
    AppointmentStatus,
    Doctor,
    User,
    UserRole,
    WorkingHours,
)
from tests.helpers import (
    DAY_30,
    DAY_31,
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
TUESDAY = MONDAY + timedelta(days=1)

SLOT_TAKEN = {
    "code": "slot_taken",
    "message": "This slot is no longer available. Please choose another one.",
}
OVERLAPPING = {
    "code": "overlapping_appointment",
    "message": "You already have an appointment at this time.",
}


@pytest.fixture
def patient(db):
    return create_user(db, "asha@example.com")


@pytest.fixture
def other(db):
    return create_user(db, "ravi@example.com")


@pytest.fixture
def doctor(db):
    """Works 09:00 to 11:00 every day."""
    return add_doctor(db)


def book(client, user, doctor_id, start=SLOT, **extra):
    if isinstance(start, datetime):
        start = start.isoformat()
    return client.post(
        "/appointments",
        json={"doctor_id": doctor_id, "start_time": start} | extra,
        headers=headers_of(user) if user else {},
    )


def saved(db):
    """Every appointment, as (patient, doctor, start, status)."""
    db.expire_all()
    return [
        (a.patient_id, a.doctor_id, a.start_time, a.status)
        for a in db.scalars(select(Appointment).order_by(Appointment.id))
    ]


def row(patient, doctor, start=SLOT, status=AppointmentStatus.BOOKED):
    return (patient.id, doctor.id, start, status)


def assert_rejected(response, status, code):
    assert response.status_code == status
    assert response.json()["code"] == code
    assert response.json()["message"]


# AC-1 Successful booking


def test_cb6_ac1_booking_creates_an_appointment(client, db, patient, doctor):
    response = book(client, patient, doctor.id)

    assert response.status_code == 201
    [appointment] = db.scalars(select(Appointment)).all()
    assert response.json() == {
        "id": appointment.id,
        "doctor_id": doctor.id,
        "start_time": "2030-03-18T09:30:00+05:30",
    }
    assert saved(db) == [row(patient, doctor)]


def test_cb6_ac1_booked_slot_is_no_longer_shown(client, patient, other, doctor):
    def free():
        return client.get(
            f"/doctors/{doctor.id}/slots",
            params={"date": str(MONDAY)},
            headers=headers_of(other),
        ).json()

    before = free()
    assert SLOT.isoformat() in before

    assert book(client, patient, doctor.id).status_code == 201

    assert free() == [slot for slot in before if slot != SLOT.isoformat()]


def test_cb6_ac1_patient_comes_from_the_token_not_the_body(
    client, db, patient, other, doctor
):
    response = book(client, patient, doctor.id, patient_id=other.id)

    assert response.status_code == 201
    assert saved(db) == [row(patient, doctor)]


@pytest.mark.parametrize(
    "sent",
    ["2030-03-18T04:00:00Z", "2030-03-17T23:00:00-05:00"],
    ids=["utc", "previous_day_elsewhere"],
)
def test_cb6_ac1_same_moment_in_another_timezone_books_the_same_slot(
    client, db, patient, other, doctor, sent
):
    response = book(client, patient, doctor.id, sent)

    assert response.status_code == 201
    assert response.json()["start_time"] == "2030-03-18T09:30:00+05:30"
    assert saved(db) == [row(patient, doctor)]
    assert book(client, other, doctor.id).json() == SLOT_TAKEN


@pytest.mark.parametrize("same_patient", [True, False], ids=["same", "another"])
def test_cb6_ac1_cancelled_slot_can_be_booked_again(
    client, db, patient, other, doctor, same_patient
):
    first = patient if same_patient else other
    add_appointment(db, first, doctor, SLOT, AppointmentStatus.CANCELLED)

    response = book(client, patient, doctor.id)

    assert response.status_code == 201
    assert saved(db) == [
        row(first, doctor, status=AppointmentStatus.CANCELLED),
        row(patient, doctor),
    ]


# AC-2 Slot already taken (the same-moment case is at the end of the file)


def test_cb6_ac2_slot_already_taken(client, db, patient, other, doctor):
    add_appointment(db, other, doctor, SLOT)

    response = book(client, patient, doctor.id)

    assert response.status_code == 409
    assert response.json() == SLOT_TAKEN
    assert saved(db) == [row(other, doctor)]


# AC-3 Booking in the past


@pytest.mark.parametrize(
    "start",
    [
        pytest.param(NOW, id="exactly_now"),
        pytest.param(NOW - timedelta(minutes=30), id="earlier_today"),
        pytest.param(at(TODAY - timedelta(days=1), 10), id="yesterday"),
    ],
)
def test_cb6_ac3_booking_in_the_past(client, db, patient, doctor, start):
    response = book(client, patient, doctor.id, start)

    assert_rejected(response, 422, "past_time")
    assert "Past appointments cannot be booked" in response.json()["message"]
    assert saved(db) == []


def test_cb6_ac3_next_slot_after_now_can_be_booked(client, patient, doctor):
    response = book(client, patient, doctor.id, at(TODAY, 10, 30))

    assert response.status_code == 201


# AC-4 Doctor unavailable


@pytest.mark.parametrize(
    "start",
    [
        pytest.param(at(TUESDAY, 9, 30), id="day_off"),
        pytest.param(at(MONDAY, 8, 30), id="before_opening"),
        pytest.param(at(MONDAY, 11), id="at_closing_time"),
        pytest.param(at(MONDAY, 10, 7), id="not_a_slot"),
        pytest.param(at(MONDAY, 10) + timedelta(seconds=1), id="one_second_late"),
    ],
)
def test_cb6_ac4_doctor_unavailable(client, db, patient, start):
    doctor = add_doctor(db, days=[MONDAY.weekday()])

    response = book(client, patient, doctor.id, start)

    assert_rejected(response, 422, "doctor_unavailable")
    assert "not available" in response.json()["message"]
    assert saved(db) == []


@pytest.mark.parametrize("start", [at(MONDAY, 9), at(MONDAY, 10, 30)])
def test_cb6_ac4_first_and_last_slot_can_be_booked(client, db, patient, start):
    doctor = add_doctor(db, days=[MONDAY.weekday()])

    assert book(client, patient, doctor.id, start).status_code == 201


# AC-5 Not logged in


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(
            b'{"doctor_id": 1, "start_time": "2030-03-18T09:30:00+05:30"}', id="valid"
        ),
        pytest.param(b"{}", id="missing_fields"),
        pytest.param(b'{"doctor_id": "x", "start_time": "soon"}', id="bad_values"),
        pytest.param(b"", id="no_body"),
    ],
)
def test_cb6_ac5_not_logged_in(client, db, body):
    add_doctor(db)

    response = client.post(
        "/appointments", content=body, headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 401
    assert response.json() == NOT_LOGGED_IN
    assert saved(db) == []


def test_cb6_ac5_malformed_json_is_rejected_before_the_login_check(client, db):
    # The one exception to "login first": FastAPI parses the body first (D11).
    add_doctor(db)

    response = client.post(
        "/appointments",
        content=b"{not json",
        headers={"Content-Type": "application/json"},
    )

    assert_rejected(response, 422, "validation_error")
    assert response.json()["fields"].keys() == {"body"}
    assert saved(db) == []


def test_cb6_ac5_expired_session_cannot_book(client, db, set_time, patient, doctor):
    headers = headers_of(patient)
    set_time(NOW + timedelta(minutes=60))

    response = client.post(
        "/appointments",
        json={"doctor_id": doctor.id, "start_time": SLOT.isoformat()},
        headers=headers,
    )

    assert response.status_code == 401
    assert response.json() == NOT_LOGGED_IN
    assert saved(db) == []


# AC-6 Overlapping booking


@pytest.mark.parametrize("same_doctor", [False, True], ids=["other_doctor", "same"])
def test_cb6_ac6_patient_already_has_an_appointment_then(
    client, db, patient, doctor, same_doctor
):
    second = doctor if same_doctor else add_doctor(db, name="Dr. Bose")
    assert book(client, patient, doctor.id).status_code == 201

    response = book(client, patient, second.id)

    assert response.status_code == 409
    assert response.json() == OVERLAPPING
    assert saved(db) == [row(patient, doctor)]


def test_cb6_ac6_another_time_is_not_an_overlap(client, db, patient, doctor):
    second = add_doctor(db, name="Dr. Bose")
    add_appointment(db, patient, doctor, SLOT)

    response = book(client, patient, second.id, at(MONDAY, 10))

    assert response.status_code == 201


# AC-8 Too far ahead (AC-7 is in test_slots.py)


def test_cb6_ac8_last_slot_of_day_30_can_be_booked(client, db, patient):
    doctor = add_doctor(db, time(0), time(23, 30))

    response = book(client, patient, doctor.id, at(DAY_30, 23))

    assert response.status_code == 201


@pytest.mark.parametrize(
    "start",
    [
        pytest.param(at(DAY_31, 0), id="first_moment_of_day_31"),
        pytest.param("2030-04-14T18:30:00Z", id="sent_in_utc"),
        pytest.param(at(DAY_31 + timedelta(days=365), 9), id="next_year"),
    ],
)
def test_cb6_ac8_too_far_ahead(client, db, patient, start):
    doctor = add_doctor(db, time(0), time(23, 30))

    response = book(client, patient, doctor.id, start)

    assert_rejected(response, 422, "too_far_ahead")
    assert "30 days" in response.json()["message"]
    assert saved(db) == []


def test_cb6_ac8_limit_counts_from_the_clinic_date(client, db, set_time, patient):
    # 20:00 UTC on the 15th is 01:30 on the 16th in India, so day 30 is 15 April.
    set_time(datetime(2030, 3, 15, 20, 0, tzinfo=UTC))
    doctor = add_doctor(db)

    assert book(client, patient, doctor.id, at(DAY_31, 9)).status_code == 201


# AC-9 Staff cannot book


def test_cb6_ac9_staff_cannot_book(client, db, doctor):
    response = client.post(
        "/appointments",
        json={"doctor_id": doctor.id, "start_time": SLOT.isoformat()},
        headers=headers_for(db, UserRole.STAFF),
    )

    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert saved(db) == []


# Order of checks (Assumptions): the first failure is the one reported


@pytest.mark.parametrize(
    ("start", "code"),
    [
        pytest.param(at(TODAY - timedelta(days=1), 10, 7), "past_time", id="past"),
        pytest.param(at(DAY_31, 10, 7), "too_far_ahead", id="too_far"),
    ],
)
def test_cb6_ac3_ac8_time_limits_are_reported_before_doctor_unavailable(
    client, patient, doctor, start, code
):
    assert_rejected(book(client, patient, doctor.id, start), 422, code)


def test_cb6_ac4_doctor_unavailable_is_reported_before_own_overlap(
    client, db, patient, doctor
):
    away = add_doctor(db, days=[TUESDAY.weekday()], name="Dr. Bose")
    add_appointment(db, patient, doctor, SLOT)

    response = book(client, patient, away.id)

    assert_rejected(response, 422, "doctor_unavailable")


def test_cb6_ac6_own_overlap_is_reported_before_slot_taken(
    client, db, patient, other, doctor
):
    second = add_doctor(db, name="Dr. Bose")
    add_appointment(db, patient, doctor, SLOT)
    add_appointment(db, other, second, SLOT)

    response = book(client, patient, second.id)

    assert response.status_code == 409
    assert response.json() == OVERLAPPING


# Invalid input and unknown doctor


@pytest.mark.parametrize(
    ("body", "fields"),
    [
        pytest.param({}, {"doctor_id", "start_time"}, id="both_missing"),
        pytest.param({"doctor_id": 1}, {"start_time"}, id="no_time"),
        pytest.param({"start_time": SLOT.isoformat()}, {"doctor_id"}, id="no_doctor"),
        pytest.param(
            {"doctor_id": 1, "start_time": "2030-03-18T09:30:00"},
            {"start_time"},
            id="no_timezone",
        ),
        pytest.param(
            {"doctor_id": 2_147_483_648, "start_time": SLOT.isoformat()},
            {"doctor_id"},
            id="big_id",
        ),
        pytest.param(
            {"doctor_id": 0, "start_time": SLOT.isoformat()},
            {"doctor_id"},
            id="zero_id",
        ),
    ],
)
def test_cb6_ac1_invalid_input_creates_nothing(client, db, patient, body, fields):
    response = client.post("/appointments", json=body, headers=headers_of(patient))

    assert_rejected(response, 422, "validation_error")
    assert response.json()["fields"].keys() == fields
    assert all(response.json()["fields"].values())
    assert saved(db) == []


@pytest.mark.parametrize(
    ("start", "code"),
    [
        pytest.param("0001-01-01T00:00:00+14:00", "past_time", id="year_1"),
        pytest.param("9999-12-31T23:30:00-14:00", "too_far_ahead", id="year_9999"),
    ],
)
def test_cb6_ac3_ac8_extreme_times_are_rejected_cleanly(
    client, db, patient, doctor, start, code
):
    response = book(client, patient, doctor.id, start)

    assert_rejected(response, 422, code)
    assert saved(db) == []


def test_cb6_ac4_unknown_doctor_is_not_found(client, db, patient):
    response = book(client, patient, 999_999)

    assert_rejected(response, 404, "doctor_not_found")
    assert saved(db) == []


# AC-2 and AC-6 with requests at the same moment


def race(engine, requests):
    """Send the bookings together, each on its own database connection.

    Every request has passed its checks before any of them inserts, and the first
    insert stays uncommitted for a moment, so the others run while it is pending.
    """
    barrier = Barrier(len(requests), timeout=10)
    inserts = []

    class RacingSession(Session):
        def scalar(self, statement, *args, **kwargs):
            if statement.is_insert:
                inserts.append(statement)
                barrier.wait()
            return super().scalar(statement, *args, **kwargs)

        def commit(self):
            time_module.sleep(0.2)
            super().commit()

    def own_session():
        with RacingSession(engine) as session:
            yield session

    def send(request):
        user, doctor_id = request
        return book(TestClient(app), user, doctor_id)

    previous = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = own_session
    try:
        with ThreadPoolExecutor(max_workers=len(requests)) as pool:
            responses = list(pool.map(send, requests))
    finally:
        if previous:
            app.dependency_overrides[get_db] = previous
        else:
            app.dependency_overrides.pop(get_db, None)

    assert len(inserts) == len(requests)  # otherwise nothing really raced
    return sorted(responses, key=lambda response: response.status_code)


@pytest.fixture
def committed(engine):
    """Two patients and two doctors that are really committed, then deleted."""
    with Session(engine, expire_on_commit=False) as session:
        patients = [create_user(session, f"cb6.race{n}@example.com") for n in (1, 2)]
        doctors = [add_doctor(session, name=f"Dr. Race {n}") for n in (1, 2)]
    try:
        yield patients, doctors
    finally:
        patient_ids = [p.id for p in patients]
        doctor_ids = [d.id for d in doctors]
        with Session(engine) as session:
            for statement in (
                delete(Appointment).where(Appointment.doctor_id.in_(doctor_ids)),
                delete(WorkingHours).where(WorkingHours.doctor_id.in_(doctor_ids)),
                delete(Doctor).where(Doctor.id.in_(doctor_ids)),
                delete(User).where(User.id.in_(patient_ids)),
            ):
                session.execute(statement)
            session.commit()


def booked_rows(engine, doctors):
    with Session(engine) as session:
        return session.execute(
            select(Appointment.patient_id, Appointment.doctor_id).where(
                Appointment.doctor_id.in_([d.id for d in doctors]),
                Appointment.status == AppointmentStatus.BOOKED,
            )
        ).all()


@pytest.mark.parametrize("attempt", range(3))
def test_cb6_ac2_two_patients_book_the_same_slot_at_once(engine, committed, attempt):
    patients, doctors = committed

    won, lost = race(engine, [(patient, doctors[0].id) for patient in patients])

    assert (won.status_code, lost.status_code) == (201, 409)
    assert lost.json() == SLOT_TAKEN
    [(patient_id, doctor_id)] = booked_rows(engine, doctors)
    assert patient_id in {p.id for p in patients}
    assert doctor_id == doctors[0].id


@pytest.mark.parametrize("attempt", range(3))
def test_cb6_ac6_one_patient_books_two_doctors_at_once(engine, committed, attempt):
    patients, doctors = committed

    won, lost = race(engine, [(patients[0], doctor.id) for doctor in doctors])

    assert (won.status_code, lost.status_code) == (201, 409)
    assert lost.json() == OVERLAPPING
    assert booked_rows(engine, doctors) == [(patients[0].id, won.json()["doctor_id"])]


@pytest.mark.parametrize("attempt", range(3))
def test_cb6_ac6_one_patient_sends_the_same_booking_twice_at_once(
    engine, committed, attempt
):
    patients, doctors = committed

    won, lost = race(engine, [(patients[0], doctors[0].id)] * 2)

    assert (won.status_code, lost.status_code) == (201, 409)
    assert lost.json() == OVERLAPPING
    assert booked_rows(engine, doctors) == [(patients[0].id, doctors[0].id)]
