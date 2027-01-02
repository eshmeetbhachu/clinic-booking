from datetime import UTC, date, datetime, timedelta

from app import clock


def test_now_is_in_clinic_time():
    assert clock.now().utcoffset() == timedelta(hours=5, minutes=30)


def test_today_uses_the_clinic_date_not_the_utc_date(monkeypatch):
    # 19:00 UTC on 1 January is 00:30 on 2 January in India.
    monkeypatch.setattr(clock, "now", lambda: datetime(2027, 1, 1, 19, tzinfo=UTC))

    assert clock.today() == date(2027, 1, 2)
