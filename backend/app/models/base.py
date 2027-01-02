from enum import Enum

from sqlalchemy import Enum as SqlEnum
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def pg_enum(enum_class: type[Enum], name: str) -> SqlEnum:
    """A PostgreSQL enum that stores the values ("no_show"), not the Python names."""
    return SqlEnum(
        enum_class, name=name, values_callable=lambda e: [member.value for member in e]
    )
