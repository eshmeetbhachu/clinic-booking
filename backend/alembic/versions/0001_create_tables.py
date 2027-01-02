"""Create users, doctors, working_hours and appointments

Revision ID: 0001
Revises:
Create Date: 2027-01-02
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column(
            "role",
            sa.Enum("patient", "staff", name="user_role"),
            server_default="patient",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "uq_users_email_lower", "users", [sa.text("lower(email)")], unique=True
    )

    op.create_table(
        "doctors",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("specialisation", sa.Text(), nullable=False),
    )

    op.create_table(
        "working_hours",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "doctor_id", sa.Integer(), sa.ForeignKey("doctors.id"), nullable=False
        ),
        sa.Column("day_of_week", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.UniqueConstraint(
            "doctor_id", "day_of_week", name="uq_working_hours_doctor_day"
        ),
        sa.CheckConstraint(
            "day_of_week BETWEEN 0 AND 6", name="ck_working_hours_day_of_week"
        ),
        sa.CheckConstraint(
            "mod(extract(epoch FROM start_time), 1800) = 0",
            name="ck_working_hours_start_on_half_hour",
        ),
        sa.CheckConstraint(
            "mod(extract(epoch FROM end_time), 1800) = 0",
            name="ck_working_hours_end_on_half_hour",
        ),
        sa.CheckConstraint(
            "end_time > start_time", name="ck_working_hours_end_after_start"
        ),
    )

    op.create_table(
        "appointments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "patient_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column(
            "doctor_id", sa.Integer(), sa.ForeignKey("doctors.id"), nullable=False
        ),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "booked",
                "cancelled",
                "completed",
                "no_show",
                name="appointment_status",
            ),
            server_default="booked",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "mod(extract(epoch FROM start_time), 1800) = 0",
            name="ck_appointments_start_on_half_hour",
        ),
    )
    # Prevent double booking (D8). Booked rows only, so cancelling frees a slot.
    op.create_index(
        "uq_appointments_doctor_start_booked",
        "appointments",
        ["doctor_id", "start_time"],
        unique=True,
        postgresql_where=sa.text("status = 'booked'"),
    )
    op.create_index(
        "uq_appointments_patient_start_booked",
        "appointments",
        ["patient_id", "start_time"],
        unique=True,
        postgresql_where=sa.text("status = 'booked'"),
    )


def downgrade() -> None:
    op.drop_table("appointments")
    op.drop_table("working_hours")
    op.drop_table("doctors")
    op.drop_table("users")
    # Dropping a table does not drop the enum types it used.
    op.execute("DROP TYPE appointment_status")
    op.execute("DROP TYPE user_role")
