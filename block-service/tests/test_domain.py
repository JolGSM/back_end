import pytest
from app.core.domain import normalize_domain


@pytest.mark.parametrize("raw,expected", [
    ("youtube.com", "youtube.com"),
    ("YouTube.COM", "youtube.com"),
    ("  youtube.com  ", "youtube.com"),
    ("youtube.com.", "youtube.com"),
    ("https://youtube.com/", "youtube.com"),
    ("https://www.youtube.com/watch?v=abc#t=1", "www.youtube.com"),
    ("http://youtube.com:8080/path", "youtube.com"),
    ("*.youtube.com", "youtube.com"),
    ("youtube.com:443", "youtube.com"),
    ("http://user@youtube.com/p", "youtube.com"),
])
def test_normalize_domain_success(raw, expected):
    assert normalize_domain(raw) == expected


@pytest.mark.parametrize("raw", [
    "", "   ", "localhost", "오타", "a..b.com", ".", "...",
    "x" * 70 + ".com",
    "a" * 300 + ".com",
])
def test_normalize_domain_rejects(raw):
    assert normalize_domain(raw) is None


def test_normalize_domain_rejects_control_chars():
    assert normalize_domain("a\x00b.com") is None
    assert normalize_domain("a\x7fb.com") is None
