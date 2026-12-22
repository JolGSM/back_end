import pytest
from pydantic import ValidationError

from app.schemas.cv import CvEventCreate


def make(start, end):
    return CvEventCreate(event_type="drowsy", start_time=start, end_time=end)


def test_both_with_timezone():
    event = make("2026-12-22T10:00:00Z", "2026-12-22T10:00:03Z")
    assert (event.end_time - event.start_time).total_seconds() == 3


def test_both_without_timezone_are_treated_as_utc():
    event = make("2026-12-22T10:00:00", "2026-12-22T10:00:03")
    assert (event.end_time - event.start_time).total_seconds() == 3
    assert event.start_time.utcoffset().total_seconds() == 0


def test_mixed_timezone_does_not_raise_type_error():
    # 한쪽에만 Z 가 붙어도 500(TypeError)이 아니라 정상 처리된다
    event = make("2026-12-22T10:00:00", "2026-12-22T10:00:03Z")
    assert (event.end_time - event.start_time).total_seconds() == 3


def test_mixed_timezone_end_before_start_is_validation_error():
    with pytest.raises(ValidationError):
        make("2026-12-22T10:00:05", "2026-12-22T10:00:03Z")


def test_end_equal_start_is_validation_error():
    with pytest.raises(ValidationError):
        make("2026-12-22T10:00:03Z", "2026-12-22T10:00:03Z")
