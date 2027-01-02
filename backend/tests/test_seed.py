import bcrypt
import pytest
from sqlalchemy import func, select

from app.models import Doctor, User, UserRole, WorkingHours
from seed import STAFF_EMAIL, SeedError, seed_doctors, seed_staff

PASSWORD = "sample-password"


def count(db, model):
    return db.scalar(select(func.count()).select_from(model))


def test_seed_adds_staff_and_doctors_with_hours(db):
    assert seed_staff(db, PASSWORD)
    assert seed_doctors(db)

    staff = db.scalars(select(User)).one()
    assert staff.role is UserRole.STAFF
    assert bcrypt.checkpw(PASSWORD.encode(), staff.password_hash.encode())
    assert count(db, Doctor) == 4
    doctors_with_hours = select(func.count(WorkingHours.doctor_id.distinct()))
    assert db.scalar(doctors_with_hours) == 4


def test_seed_twice_changes_nothing(db):
    seed_staff(db, PASSWORD)
    seed_doctors(db)
    db.flush()
    password_hash = db.scalars(select(User)).one().password_hash
    hours = count(db, WorkingHours)
    db.scalars(select(Doctor).limit(1)).one().name = "Dr. Renamed"

    assert not seed_staff(db, "another-password")
    assert not seed_doctors(db)

    assert db.scalars(select(User)).one().password_hash == password_hash
    assert count(db, Doctor) == 4
    assert count(db, WorkingHours) == hours


def test_seed_never_turns_a_patient_into_staff(db):
    patient = User(name="Patient", email=STAFF_EMAIL.upper(), password_hash="x")
    db.add(patient)
    db.flush()

    with pytest.raises(SeedError):
        seed_staff(db, PASSWORD)
    assert patient.role is UserRole.PATIENT


@pytest.mark.parametrize("password", ["short", "x" * 73, "é" * 37])
def test_seed_rejects_an_unusable_password(db, password):
    with pytest.raises(SeedError):
        seed_staff(db, password)
    assert count(db, User) == 0
