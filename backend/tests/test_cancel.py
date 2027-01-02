"""CB-8 Cancel an appointment: POST /appointments/{id}/cancel.

AC-1's "and confirm" is the frontend's dialog, so it isn't tested here. The tests
at the end cover the row lock (D9), which makes changes to one appointment wait
their turn.
"""

import time as time_module
from concurrent.futures import ThreadPoolExecutor
from datetime import date, time, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, text, update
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
PAST_SLOT = at(TODAY - timedelta(days=1), 9, 30)
MISSING_ID = 999_999
# The database's now() is its real clock, and stands still inside the db fixture's
# transaction, so rows start with a much older updated_at. Any write then shows.
LONG_AGO = at(date(2000, 1, 1), 12)

NOT_FOUND = {
    "code": "appointment_not_found",
    "message": "We couldn't find this appointment.",
}
ALREADY_CANCELLED = {
    "code": "already_cancelled",
    "message": "This appointment is already cancelled.",
}
CLOSED = {
    "code": "appointment_closed",
    "message": "Completed or no-show appointments cannot be cancelled.",
}
PAST = {
    "code": "past_appointment",
    "message": "Past appointments cannot be cancelled.",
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


def appointment_for(db, patient, doctor, start=SLOT, status=AppointmentStatus.BOOKED):
    appointment = add_appointment(db, patient, doctor, start, status)
    appointment.updated_at = LONG_AGO
    db.commit()
    return appointment


def cancel(client, db, appointment_id, headers, **request):
    # Forget loaded rows, as a real request would start without them.
    db.expire_all()
    return client.post(
        f"/appointments/{appointment_id}/cancel", headers=headers, **request
    )


def rows(db):
    """Every appointment by id, as (patient, doctor, status, start, updated)."""
    db.expire_all()
    return {
        a.id: (a.patient_id, a.doctor_id, a.status, a.start_time, a.updated_at)
        for a in db.scalars(select(Appointment))
    }


def assert_rejected(response, status, body):
    assert response.status_code == status
    assert response.json() == body


def free_slots(client, db, user, doctor, day=MONDAY):
    db.expire_all()
    response = client.get(
        f"/doctors/{doctor.id}/slots",
        params={"date": str(day)},
        headers=headers_of(user),
    )
    assert response.status_code == 200
    return response.json()


# AC-1 Successful cancellation


def test_cb8_ac1_cancelling_returns_the_appointment(client, db, patient, doctor):
    appointment = appointment_for(db, patient, doctor)

    response = cancel(client, db, appointment.id, headers_of(patient))

    assert response.status_code == 200
    assert response.json() == {
        "id": appointment.id,
        "doctor_id": doctor.id,
        "start_time": "2030-03-18T09:30:00+05:30",
    }


def test_cb8_ac1_status_becomes_cancelled_and_only_that_row_changes(
    client, db, patient, other, doctor
):
    target = appointment_for(db, patient, doctor)
    appointment_for(db, patient, doctor, at(MONDAY, 10))
    appointment_for(db, other, doctor, at(MONDAY, 10, 30))
    before = rows(db)

    assert cancel(client, db, target.id, headers_of(patient)).status_code == 200

    after = rows(db)
    assert after.keys() == before.keys()  # the row is kept
    patient_id, doctor_id, status, start, updated = after.pop(target.id)
    assert (patient_id, doctor_id, start) == (patient.id, doctor.id, SLOT)
    assert status is AppointmentStatus.CANCELLED
    assert updated > LONG_AGO
    del before[target.id]
    assert after == before


def test_cb8_ac1_cancelled_appointment_leaves_the_upcoming_list(
    client, db, patient, doctor
):
    target = appointment_for(db, patient, doctor)
    kept = appointment_for(db, patient, doctor, at(MONDAY, 10))

    def listed():
        db.expire_all()
        response = client.get("/appointments/mine", headers=headers_of(patient))
        assert response.status_code == 200
        return [item["id"] for item in response.json()]

    assert listed() == [target.id, kept.id]

    assert cancel(client, db, target.id, headers_of(patient)).status_code == 200

    assert listed() == [kept.id]


def test_cb8_ac1_can_cancel_one_second_before_the_start(
    client, db, set_time, patient, doctor
):
    appointment = appointment_for(db, patient, doctor)
    set_time(SLOT - timedelta(seconds=1))

    response = cancel(client, db, appointment.id, headers_of(patient))

    assert response.status_code == 200
    assert rows(db)[appointment.id][2] is AppointmentStatus.CANCELLED


# AC-2 Someone else's appointment


@pytest.mark.parametrize("start", [SLOT, PAST_SLOT], ids=["future", "past"])
@pytest.mark.parametrize("status", list(AppointmentStatus), ids=lambda s: s.value)
def test_cb8_ac2_another_patients_appointment_looks_missing(
    client, db, patient, other, doctor, status, start
):
    theirs = appointment_for(db, other, doctor, start, status)
    before = rows(db)
    headers = headers_of(patient)

    response = cancel(client, db, theirs.id, headers)
    missing = cancel(client, db, MISSING_ID, headers)

    assert_rejected(response, 404, NOT_FOUND)
    assert (response.status_code, response.content) == (
        missing.status_code,
        missing.content,
    )
    assert rows(db) == before


@pytest.mark.parametrize("where", ["json", "params"])
def test_cb8_ac2_sending_the_owners_patient_id_changes_nothing(
    client, db, patient, other, doctor, where
):
    theirs = appointment_for(db, other, doctor)
    before = rows(db)

    response = cancel(
        client,
        db,
        theirs.id,
        headers_of(patient),
        **{where: {"patient_id": other.id}},
    )

    assert_rejected(response, 404, NOT_FOUND)
    assert rows(db) == before


def test_cb8_ac2_staff_cannot_cancel(client, db, patient, doctor):
    appointment = appointment_for(db, patient, doctor)
    before = rows(db)

    response = cancel(client, db, appointment.id, headers_for(db, UserRole.STAFF))

    assert_rejected(response, 403, FORBIDDEN)
    assert rows(db) == before


@pytest.mark.parametrize("bad_id", ["0", "abc", "2147483648"])
def test_cb8_ac2_invalid_id_is_a_validation_error(client, db, patient, doctor, bad_id):
    appointment_for(db, patient, doctor)
    before = rows(db)

    response = cancel(client, db, bad_id, headers_of(patient))

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert rows(db) == before


def test_cb8_ac2_largest_id_is_just_not_found(client, db, patient):
    response = cancel(client, db, 2_147_483_647, headers_of(patient))

    assert_rejected(response, 404, NOT_FOUND)


# AC-3 Already cancelled


def test_cb8_ac3_cancelling_twice(client, db, patient, doctor):
    appointment = appointment_for(db, patient, doctor)
    headers = headers_of(patient)
    assert cancel(client, db, appointment.id, headers).status_code == 200
    # Age the row again, so that a second write would show.
    db.execute(update(Appointment).values(updated_at=LONG_AGO))
    db.commit()
    before = rows(db)

    response = cancel(client, db, appointment.id, headers)

    assert_rejected(response, 409, ALREADY_CANCELLED)
    assert rows(db) == before


def test_cb8_ac3_past_cancelled_appointment_says_already_cancelled(
    client, db, patient, doctor
):
    appointment = appointment_for(
        db, patient, doctor, PAST_SLOT, AppointmentStatus.CANCELLED
    )
    before = rows(db)

    response = cancel(client, db, appointment.id, headers_of(patient))

    assert_rejected(response, 409, ALREADY_CANCELLED)
    assert rows(db) == before


# AC-4 Completed or no-show


@pytest.mark.parametrize("start", [SLOT, PAST_SLOT], ids=["future", "past"])
@pytest.mark.parametrize(
    "status",
    [AppointmentStatus.COMPLETED, AppointmentStatus.NO_SHOW],
    ids=lambda s: s.value,
)
def test_cb8_ac4_completed_or_no_show_cannot_be_cancelled(
    client, db, patient, doctor, status, start
):
    appointment = appointment_for(db, patient, doctor, start, status)
    before = rows(db)

    response = cancel(client, db, appointment.id, headers_of(patient))

    assert_rejected(response, 409, CLOSED)
    assert rows(db) == before


# AC-5 Slot released


def test_cb8_ac5_another_patient_sees_and_books_the_freed_slot(
    client, db, patient, other, doctor
):
    appointment = appointment_for(db, patient, doctor)
    before = free_slots(client, db, other, doctor)
    assert SLOT.isoformat() not in before

    assert cancel(client, db, appointment.id, headers_of(patient)).status_code == 200

    assert free_slots(client, db, other, doctor) == sorted([*before, SLOT.isoformat()])
    db.expire_all()
    booked = client.post(
        "/appointments",
        json={"doctor_id": doctor.id, "start_time": SLOT.isoformat()},
        headers=headers_of(other),
    )
    assert booked.status_code == 201


def test_cb8_ac5_slot_outside_changed_working_hours_is_not_shown(
    client, db, patient, other, doctor
):
    appointment = appointment_for(db, patient, doctor)
    db.execute(
        update(WorkingHours)
        .where(WorkingHours.doctor_id == doctor.id)
        .values(start_time=time(10))
    )
    db.commit()

    assert cancel(client, db, appointment.id, headers_of(patient)).status_code == 200

    assert free_slots(client, db, other, doctor) == [
        at(MONDAY, 10).isoformat(),
        at(MONDAY, 10, 30).isoformat(),
    ]


@pytest.mark.parametrize(
    "later",
    [SLOT, SLOT + timedelta(minutes=1)],
    ids=["at_its_start", "after_its_start"],
)
def test_cb8_ac5_freed_slot_is_not_shown_once_its_time_has_passed(
    client, db, set_time, patient, other, doctor, later
):
    appointment = appointment_for(db, patient, doctor)
    assert cancel(client, db, appointment.id, headers_of(patient)).status_code == 200
    assert SLOT.isoformat() in free_slots(client, db, other, doctor)

    set_time(later)

    assert free_slots(client, db, other, doctor) == [
        at(MONDAY, 10).isoformat(),
        at(MONDAY, 10, 30).isoformat(),
    ]


# AC-6 Past appointment


@pytest.mark.parametrize(
    "now",
    [
        pytest.param(SLOT, id="exactly_at_the_start"),
        pytest.param(SLOT + timedelta(seconds=1), id="one_second_after"),
        pytest.param(SLOT + timedelta(days=30), id="a_month_after"),
    ],
)
def test_cb8_ac6_past_appointment_cannot_be_cancelled(
    client, db, set_time, patient, doctor, now
):
    appointment = appointment_for(db, patient, doctor)
    before = rows(db)
    set_time(now)

    response = cancel(client, db, appointment.id, headers_of(patient))

    assert_rejected(response, 409, PAST)
    assert rows(db) == before


# AC-7 Not logged in


def test_cb8_ac7_not_logged_in(client, db, patient, doctor):
    appointment = appointment_for(db, patient, doctor)
    before = rows(db)

    response = cancel(client, db, appointment.id, {})

    assert_rejected(response, 401, NOT_LOGGED_IN)
    assert rows(db) == before


def test_cb8_ac7_expired_session_cannot_cancel(client, db, set_time, patient, doctor):
    appointment = appointment_for(db, patient, doctor)
    before = rows(db)
    headers = headers_of(patient)
    set_time(NOW + timedelta(minutes=60))

    response = cancel(client, db, appointment.id, headers)

    assert_rejected(response, 401, NOT_LOGGED_IN)
    assert rows(db) == before


# The row lock (D9), on separate connections with really committed rows


@pytest.fixture
def committed(engine):
    """A patient with a booked appointment, really committed and then deleted."""
    with Session(engine, expire_on_commit=False) as session:
        patient = create_user(session, "cb8.race@example.com")
        doctor = add_doctor(session, name="Dr. Cancel Race")
        appointment = appointment_for(session, patient, doctor)
    try:
        yield patient, appointment.id
    finally:
        with Session(engine) as session:
            for statement in (
                delete(Appointment).where(Appointment.doctor_id == doctor.id),
                delete(WorkingHours).where(WorkingHours.doctor_id == doctor.id),
                delete(Doctor).where(Doctor.id == doctor.id),
                delete(User).where(User.id == patient.id),
            ):
                session.execute(statement)
            session.commit()


@pytest.fixture
def own_sessions(engine):
    """Give every request its own session. Call with the session class to use."""
    previous = app.dependency_overrides.get(get_db)

    def use(session_class=Session):
        def own_session():
            with session_class(engine) as session:
                # A request that is never let through fails instead of hanging.
                session.connection().exec_driver_sql("SET LOCAL lock_timeout = '10s'")
                yield session

        app.dependency_overrides[get_db] = own_session

    try:
        yield use
    finally:
        if previous:
            app.dependency_overrides[get_db] = previous
        else:
            app.dependency_overrides.pop(get_db, None)


def backend_pid(session):
    return session.connection().exec_driver_sql("SELECT pg_backend_pid()").scalar_one()


def is_blocking(engine, pid):
    """Whether another connection is waiting for a lock that this one holds."""
    query = text(
        "SELECT count(*) FROM pg_stat_activity "
        "WHERE wait_event_type = 'Lock' AND :pid = ANY(pg_blocking_pids(pid))"
    )
    # A new transaction each time, because PostgreSQL caches this view within one.
    with engine.connect() as connection:
        return connection.execute(query, {"pid": pid}).scalar_one() > 0


def wait_until(condition, what):
    deadline = time_module.monotonic() + 5
    while not condition():
        assert time_module.monotonic() < deadline, f"timed out waiting for {what}"
        time_module.sleep(0.02)


def send_cancel(patient, appointment_id):
    return TestClient(app).post(
        f"/appointments/{appointment_id}/cancel", headers=headers_of(patient)
    )


def committed_status(engine, appointment_id):
    with Session(engine) as session:
        return session.get(Appointment, appointment_id).status


def test_cb8_ac3_two_cancels_at_once_cancel_only_once(engine, committed, own_sessions):
    patient, appointment_id = committed
    commits = []

    class HeldCommitSession(Session):
        def commit(self):
            # Don't commit until the other request has either read the row and
            # got this far too, or is waiting for the lock on it.
            commits.append(self)
            pid = backend_pid(self)
            wait_until(
                lambda: len(commits) == 2 or is_blocking(engine, pid),
                "the other request",
            )
            super().commit()

    own_sessions(HeldCommitSession)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(send_cancel, patient, appointment_id) for _ in range(2)]
        responses = [future.result(timeout=20) for future in futures]

    won, lost = sorted(responses, key=lambda response: response.status_code)
    assert (won.status_code, lost.status_code) == (200, 409)
    assert lost.json() == ALREADY_CANCELLED
    assert committed_status(engine, appointment_id) is AppointmentStatus.CANCELLED


def test_cb8_ac4_cancel_waits_for_an_uncommitted_completion(
    engine, committed, own_sessions
):
    patient, appointment_id = committed
    own_sessions()

    # The locking session is inside the pool, so a failure releases the lock
    # before the pool waits for the request to finish.
    with ThreadPoolExecutor(max_workers=1) as pool:
        with Session(engine) as staff:
            appointment = staff.scalar(
                select(Appointment)
                .where(Appointment.id == appointment_id)
                .with_for_update()
            )
            appointment.status = AppointmentStatus.COMPLETED
            staff.flush()
            pid = backend_pid(staff)

            request = pool.submit(send_cancel, patient, appointment_id)
            wait_until(lambda: is_blocking(engine, pid), "the cancel to be blocked")
            assert not request.done()
            staff.commit()

        response = request.result(timeout=20)

    assert_rejected(response, 409, CLOSED)
    assert committed_status(engine, appointment_id) is AppointmentStatus.COMPLETED


def test_cb8_ac2_another_patients_appointment_is_never_waited_for(
    engine, committed, own_sessions
):
    """Waiting for its lock would show that the appointment exists."""
    _, appointment_id = committed
    own_sessions()

    with Session(engine, expire_on_commit=False) as session:
        intruder = create_user(session, "cb8.intruder@example.com")
    try:
        with Session(engine) as staff:
            staff.scalar(
                select(Appointment)
                .where(Appointment.id == appointment_id)
                .with_for_update()
            )
            # If this waited, the request's lock_timeout would fail the test.
            response = send_cancel(intruder, appointment_id)
    finally:
        with Session(engine) as session:
            session.execute(delete(User).where(User.id == intruder.id))
            session.commit()

    assert_rejected(response, 404, NOT_FOUND)
    assert committed_status(engine, appointment_id) is AppointmentStatus.BOOKED
