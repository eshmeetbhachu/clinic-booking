"""CB-6 AC-7 View free slots: GET /doctors/{id}/slots?date=.

The "none are available" message is page behaviour, checked in the browser.
Here that case is the empty list.
"""

from datetime import UTC, date, datetime, time, timedelta

import pytest

from app.models import AppointmentStatus, UserRole
from tests.helpers import (
    DAY_30,
    DAY_31,
    FORBIDDEN,
    MONDAY,
    NOT_LOGGED_IN,
    TODAY,
    add_appointment,
    add_doctor,
    at,
    create_user,
    headers_for,
    headers_of,
)

pytestmark = pytest.mark.usefixtures("set_time")


@pytest.fixture
def headers(db):
    return headers_for(db, UserRole.PATIENT)


def get_slots(client, doctor_id, day, headers):
    return client.get(
        f"/doctors/{doctor_id}/slots", params={"date": str(day)}, headers=headers
    )


def times(day, *clock_times):
    """The response for these "HH:MM" slots: ISO strings in clinic time."""
    return [f"{day}T{value}:00+05:30" for value in clock_times]


def assert_slots(response, expected):
    assert response.status_code == 200
    assert response.json() == expected


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        pytest.param(
            time(9), time(11), ["09:00", "09:30", "10:00", "10:30"], id="on_the_hour"
        ),
        pytest.param(time(14, 30), time(16), ["14:30", "15:00", "15:30"], id="half"),
        pytest.param(time(9), time(9, 30), ["09:00"], id="one_slot"),
    ],
)
def test_cb6_ac7_every_slot_is_inside_working_hours(
    client, db, headers, start, end, expected
):
    doctor = add_doctor(db, start, end, days=[MONDAY.weekday()])

    response = get_slots(client, doctor.id, MONDAY, headers)

    assert_slots(response, times(MONDAY, *expected))


@pytest.mark.parametrize("days", [[], [1]], ids=["no_hours", "other_weekday"])
def test_cb6_ac7_day_off_has_no_slots(client, db, headers, days):
    doctor = add_doctor(db, days=days)

    assert_slots(get_slots(client, doctor.id, MONDAY, headers), [])


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        pytest.param(at(TODAY, 10), ["10:30"], id="slot_starting_now_is_hidden"),
        pytest.param(
            at(TODAY, 10) - timedelta(seconds=1),
            ["10:00", "10:30"],
            id="one_second_before",
        ),
        pytest.param(at(TODAY, 10, 30), [], id="all_passed"),
    ],
)
def test_cb6_ac7_today_shows_only_later_slots(client, db, set_time, now, expected):
    set_time(now)
    doctor = add_doctor(db)
    headers = headers_for(db, UserRole.PATIENT)

    response = get_slots(client, doctor.id, TODAY, headers)

    assert_slots(response, times(TODAY, *expected))


@pytest.mark.parametrize("status", list(AppointmentStatus), ids=lambda s: s.value)
def test_cb6_ac7_only_a_booked_appointment_hides_a_slot(client, db, headers, status):
    doctor = add_doctor(db)
    other = create_user(db, "other@example.com")
    add_appointment(db, other, doctor, at(MONDAY, 9, 30), status)
    free = ["09:00", "09:30", "10:00", "10:30"]
    if status is AppointmentStatus.BOOKED:
        free.remove("09:30")

    response = get_slots(client, doctor.id, MONDAY, headers)

    assert_slots(response, times(MONDAY, *free))


def test_cb6_ac7_another_doctors_booking_does_not_matter(client, db, headers):
    doctor = add_doctor(db)
    busy = add_doctor(db, name="Dr. Bose")
    other = create_user(db, "other@example.com")
    add_appointment(db, other, busy, at(MONDAY, 9, 30))

    response = get_slots(client, doctor.id, MONDAY, headers)

    assert_slots(response, times(MONDAY, "09:00", "09:30", "10:00", "10:30"))


def test_cb6_ac7_my_own_booking_elsewhere_does_not_hide_a_slot(client, db):
    # Free means free for the doctor. Booking it anyway is refused by AC-6.
    doctor = add_doctor(db)
    busy = add_doctor(db, name="Dr. Bose")
    patient = create_user(db, "me@example.com")
    add_appointment(db, patient, busy, at(MONDAY, 9, 30))

    response = get_slots(client, doctor.id, MONDAY, headers_of(patient))

    assert_slots(response, times(MONDAY, "09:00", "09:30", "10:00", "10:30"))


def test_cb6_ac7_day_30_has_slots(client, db, headers):
    doctor = add_doctor(db)

    response = get_slots(client, doctor.id, DAY_30, headers)

    assert_slots(response, times(DAY_30, "09:00", "09:30", "10:00", "10:30"))


@pytest.mark.parametrize(
    ("day", "code", "words"),
    [
        pytest.param(DAY_31, "too_far_ahead", "30 days", id="day_31"),
        pytest.param(date(9999, 12, 31), "too_far_ahead", "30 days", id="year_9999"),
        pytest.param(TODAY - timedelta(days=1), "past_time", "Past", id="yesterday"),
        pytest.param(date(1, 1, 1), "past_time", "Past", id="year_1"),
    ],
)
def test_cb6_ac7_date_outside_the_booking_window_is_rejected(
    client, db, headers, day, code, words
):
    doctor = add_doctor(db)

    response = get_slots(client, doctor.id, day.isoformat(), headers)

    assert response.status_code == 422
    assert response.json()["code"] == code
    assert words in response.json()["message"]


def test_cb6_ac7_clinic_date_is_used_when_utc_is_a_day_behind(client, db, set_time):
    # 20:00 UTC on the 15th is 01:30 on the 16th in India.
    set_time(datetime(2030, 3, 15, 20, 0, tzinfo=UTC))
    doctor = add_doctor(db, time(1), time(3))
    headers = headers_for(db, UserRole.PATIENT)
    today, yesterday = date(2030, 3, 16), date(2030, 3, 15)

    assert_slots(
        get_slots(client, doctor.id, today, headers),
        times(today, "02:00", "02:30"),
    )
    assert get_slots(client, doctor.id, yesterday, headers).json()["code"] == (
        "past_time"
    )
    # 30 days after the clinic's date, which is 31 after the UTC date.
    assert get_slots(client, doctor.id, DAY_31, headers).status_code == 200


def test_cb6_ac7_unknown_doctor_is_not_found(client, headers):
    response = get_slots(client, 999_999, MONDAY, headers)

    assert response.status_code == 404
    assert response.json()["code"] == "doctor_not_found"


@pytest.mark.parametrize(
    ("doctor_id", "params", "field"),
    [
        pytest.param(1, {"date": "tomorrow"}, "date", id="not_a_date"),
        pytest.param(1, {"date": "2030-02-30"}, "date", id="no_such_date"),
        pytest.param(1, {}, "date", id="no_date"),
        pytest.param(2_147_483_648, {"date": "2030-03-18"}, "doctor_id", id="big_id"),
        pytest.param(0, {"date": "2030-03-18"}, "doctor_id", id="zero_id"),
    ],
)
def test_cb6_ac7_invalid_input_is_rejected(client, headers, doctor_id, params, field):
    response = client.get(f"/doctors/{doctor_id}/slots", params=params, headers=headers)

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert response.json()["fields"].keys() == {field}


def test_cb6_ac7_slots_need_a_login(client, db):
    doctor = add_doctor(db)

    response = get_slots(client, doctor.id, MONDAY, headers={})

    assert response.status_code == 401
    assert response.json() == NOT_LOGGED_IN


def test_cb6_ac7_staff_cannot_view_slots(client, db):
    doctor = add_doctor(db)

    response = get_slots(client, doctor.id, MONDAY, headers_for(db, UserRole.STAFF))

    assert response.status_code == 403
    assert response.json() == FORBIDDEN
