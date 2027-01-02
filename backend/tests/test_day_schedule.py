"""CB-10 View a day's appointments: GET /appointments?date=.

AC-2's "when I open the page" and AC-3's message are the frontend's, so here only
the request without a date and the empty list are checked. The page works out today
itself and always sends a date.
"""

from datetime import timedelta

import pytest
from sqlalchemy import event

from app.models import Appointment, AppointmentStatus, UserRole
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
    headers_of,
)

pytestmark = pytest.mark.usefixtures("set_time")

SLOT = at(MONDAY, 9, 30)
ONE_DAY = timedelta(days=1)


def add_patient(db, name, email):
    patient = create_user(db, email)
    patient.name = name
    db.commit()
    return patient


@pytest.fixture
def staff(db):
    return create_user(db, "staff@example.com", UserRole.STAFF)


@pytest.fixture
def patient(db):
    return add_patient(db, "Asha Rao", "asha@example.com")


@pytest.fixture
def other(db):
    return add_patient(db, "Ravi Iyer", "ravi@example.com")


@pytest.fixture
def doctor(db):
    return add_doctor(db)


def day_view(client, db, headers, **params):
    # Forget loaded rows, as a real request would start without them.
    db.expire_all()
    return client.get("/appointments", headers=headers, params=params)


def listed(client, db, staff, **params):
    response = day_view(client, db, headers_of(staff), **params)
    assert response.status_code == 200
    return response.json()


def listed_ids(client, db, staff, **params):
    return [row["id"] for row in listed(client, db, staff, **params)]


def item(appointment, doctor, patient, start_time, status="booked"):
    return {
        "id": appointment.id,
        "start_time": start_time,
        "status": status,
        "doctor": {
            "id": doctor.id,
            "name": doctor.name,
            "specialisation": doctor.specialisation,
        },
        "patient": {"name": patient.name, "email": patient.email},
    }


# AC-1 Day list


def test_cb10_ac1_every_status_in_time_order_with_details(
    client, db, staff, patient, other
):
    mehta = add_doctor(db)
    bose = add_doctor(db, name="Dr. Bose")
    bose.specialisation = "Cardiology"
    db.commit()
    # Created out of time order.
    no_show = add_appointment(
        db, other, mehta, at(MONDAY, 15), AppointmentStatus.NO_SHOW
    )
    booked = add_appointment(db, patient, bose, at(MONDAY, 9))
    completed = add_appointment(
        db, patient, mehta, at(MONDAY, 11, 30), AppointmentStatus.COMPLETED
    )
    cancelled = add_appointment(
        db, other, bose, at(MONDAY, 9, 30), AppointmentStatus.CANCELLED
    )

    # Exact equality also shows that no password hash, role or patient id is sent.
    assert listed(client, db, staff, date=MONDAY.isoformat()) == [
        item(booked, bose, patient, "2030-03-18T09:00:00+05:30"),
        item(cancelled, bose, other, "2030-03-18T09:30:00+05:30", "cancelled"),
        item(completed, mehta, patient, "2030-03-18T11:30:00+05:30", "completed"),
        item(no_show, mehta, other, "2030-03-18T15:00:00+05:30", "no_show"),
    ]


def test_cb10_ac1_same_time_is_ordered_by_doctor_name(
    client, db, staff, patient, other
):
    # Ids run the opposite way to the names.
    zaidi = add_doctor(db, name="Dr. Zaidi")
    mehta = add_doctor(db, name="Dr. Mehta")
    bose = add_doctor(db, name="Dr. Bose")
    third = add_patient(db, "Meena Das", "meena@example.com")
    with_zaidi = add_appointment(db, patient, zaidi, SLOT)
    with_mehta = add_appointment(db, other, mehta, SLOT)
    with_bose = add_appointment(db, third, bose, SLOT)

    assert listed_ids(client, db, staff, date=MONDAY.isoformat()) == [
        with_bose.id,
        with_mehta.id,
        with_zaidi.id,
    ]


def test_cb10_ac1_same_time_and_doctor_name_is_ordered_by_id(
    client, db, staff, patient, doctor
):
    # Chosen ids, inserted highest first, so insertion order isn't id order.
    for appointment_id in (1003, 1002, 1001):
        db.add(
            Appointment(
                id=appointment_id,
                patient_id=patient.id,
                doctor_id=doctor.id,
                start_time=SLOT,
                status=AppointmentStatus.CANCELLED,
            )
        )
        db.commit()

    ids = listed_ids(client, db, staff, date=MONDAY.isoformat())

    assert ids == [1001, 1002, 1003]


def test_cb10_ac1_slot_cancelled_and_booked_again_shows_both(
    client, db, staff, patient, other, doctor
):
    cancelled = add_appointment(db, patient, doctor, SLOT, AppointmentStatus.CANCELLED)
    rebooked = add_appointment(db, other, doctor, SLOT)

    assert listed(client, db, staff, date=MONDAY.isoformat()) == [
        item(cancelled, doctor, patient, "2030-03-18T09:30:00+05:30", "cancelled"),
        item(rebooked, doctor, other, "2030-03-18T09:30:00+05:30"),
    ]


def test_cb10_ac1_day_runs_from_midnight_to_midnight_in_clinic_time(
    client, db, staff, patient, doctor
):
    add_appointment(db, patient, doctor, at(MONDAY - ONE_DAY, 23, 30))
    first = add_appointment(db, patient, doctor, at(MONDAY, 0))
    last = add_appointment(db, patient, doctor, at(MONDAY, 23, 30))
    add_appointment(db, patient, doctor, at(MONDAY + ONE_DAY, 0))

    rows = listed(client, db, staff, date=MONDAY.isoformat())

    assert [(row["id"], row["start_time"]) for row in rows] == [
        (first.id, "2030-03-18T00:00:00+05:30"),
        (last.id, "2030-03-18T23:30:00+05:30"),
    ]


@pytest.mark.parametrize(
    "day",
    [TODAY - timedelta(days=90), TODAY + timedelta(days=90)],
    ids=["past", "future"],
)
def test_cb10_ac1_past_and_future_days_can_be_chosen(
    client, db, staff, patient, doctor, day
):
    appointment = add_appointment(db, patient, doctor, at(day, 10))
    add_appointment(db, patient, doctor, at(TODAY, 10, 30))

    assert listed_ids(client, db, staff, date=day.isoformat()) == [appointment.id]


def test_cb10_ac1_browsers_are_told_not_to_store_the_list(
    client, db, staff, patient, doctor
):
    add_appointment(db, patient, doctor, SLOT)

    response = day_view(client, db, headers_of(staff), date=MONDAY.isoformat())

    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"


def test_cb10_ac1_list_is_loaded_without_extra_queries_or_password_hashes(
    client, db, staff
):
    def statements_for(expected_items):
        headers = headers_of(staff)
        statements = []

        def record(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)

        connection = db.get_bind()
        event.listen(connection, "before_cursor_execute", record)
        try:
            response = day_view(client, db, headers, date=MONDAY.isoformat())
        finally:
            event.remove(connection, "before_cursor_execute", record)

        assert response.status_code == 200
        assert len(response.json()) == expected_items
        assert statements  # otherwise the listener saw nothing
        return statements

    def add_row(number):
        patient = add_patient(db, f"Patient {number}", f"p{number}@example.com")
        doctor = add_doctor(db, name=f"Dr. {number}")
        add_appointment(db, patient, doctor, SLOT)

    add_row(0)
    for_one = statements_for(1)

    for number in (1, 2, 3):
        add_row(number)
    for_four = statements_for(4)

    assert len(for_four) == len(for_one)
    # Only the query that loads the logged-in user may read a password hash.
    reading_hashes = [s for s in for_four if "password_hash" in s]
    assert len(reading_hashes) == 1
    assert "appointments" not in reading_hashes[0]


# AC-2 Default day


@pytest.mark.parametrize(
    "now",
    [
        pytest.param(NOW, id="morning"),
        # 18:45 the day before in UTC.
        pytest.param(at(MONDAY, 0, 15), id="just_after_midnight"),
        pytest.param(at(MONDAY, 23, 59), id="just_before_midnight"),
    ],
)
def test_cb10_ac2_no_date_gives_today_in_clinic_time(
    client, db, set_time, staff, patient, doctor, now
):
    today = now.date()
    add_appointment(db, patient, doctor, at(today - ONE_DAY, 23, 30))
    first = add_appointment(db, patient, doctor, at(today, 0))
    last = add_appointment(db, patient, doctor, at(today, 23, 30))
    add_appointment(db, patient, doctor, at(today + ONE_DAY, 0))
    set_time(now)

    assert listed_ids(client, db, staff) == [first.id, last.id]


# AC-3 Empty day


def test_cb10_ac3_day_with_no_appointments_gives_an_empty_list(client, db, staff):
    assert listed(client, db, staff, date=MONDAY.isoformat()) == []


def test_cb10_ac3_neighbouring_days_do_not_fill_an_empty_day(
    client, db, staff, patient, doctor
):
    add_appointment(db, patient, doctor, at(MONDAY - ONE_DAY, 23, 30))
    add_appointment(db, patient, doctor, at(MONDAY + ONE_DAY, 0))

    assert listed(client, db, staff, date=MONDAY.isoformat()) == []


# AC-4 Patients blocked


@pytest.mark.parametrize(
    "params", [{}, {"date": MONDAY.isoformat()}], ids=["no_date", "date"]
)
@pytest.mark.parametrize("own", [False, True], ids=["anothers", "own"])
def test_cb10_ac4_patient_is_refused_and_gets_no_data(
    client, db, patient, other, doctor, params, own
):
    day = MONDAY if params else TODAY
    add_appointment(db, patient if own else other, doctor, at(day, 15))

    response = day_view(client, db, headers_of(patient), **params)

    assert response.status_code == 403
    assert response.json() == FORBIDDEN


def test_cb10_ac4_not_logged_in_gets_no_data(client, db, patient, doctor):
    add_appointment(db, patient, doctor, SLOT)

    response = day_view(client, db, {}, date=MONDAY.isoformat())

    assert response.status_code == 401
    assert response.json() == NOT_LOGGED_IN


def test_cb10_ac4_access_is_checked_before_the_date(client, db, patient):
    refused = day_view(client, db, headers_of(patient), date="abc")
    not_logged_in = day_view(client, db, {}, date="abc")

    assert (refused.status_code, refused.json()) == (403, FORBIDDEN)
    assert (not_logged_in.status_code, not_logged_in.json()) == (401, NOT_LOGGED_IN)


def test_cb10_ac4_expired_session_gets_no_data(
    client, db, set_time, staff, patient, doctor
):
    add_appointment(db, patient, doctor, SLOT)
    headers = headers_of(staff)
    set_time(NOW + timedelta(minutes=60))

    response = day_view(client, db, headers, date=MONDAY.isoformat())

    assert response.status_code == 401
    assert response.json() == NOT_LOGGED_IN


# The chosen day must be a real date in the supported range


@pytest.mark.parametrize(
    "value",
    ["abc", "2030-02-30", "", "1999-12-31", "2101-01-01", "9999-12-31"],
    ids=["text", "no_such_day", "empty", "too_early", "too_late", "last_date"],
)
def test_cb10_ac1_invalid_date_is_rejected_with_a_message(client, db, staff, value):
    response = day_view(client, db, headers_of(staff), date=value)

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "validation_error"
    assert list(body["fields"]) == ["date"]
    assert body["fields"]["date"]


@pytest.mark.parametrize("value", ["2000-01-01", "2100-12-31"])
def test_cb10_ac1_first_and_last_supported_dates_are_accepted(client, db, staff, value):
    assert listed(client, db, staff, date=value) == []
