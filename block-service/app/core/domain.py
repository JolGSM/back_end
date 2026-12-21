"""차단 규칙으로 들어온 입력을 도메인으로 정규화한다.

에이전트가 DNS 질의와 대조하는 값과 형식이 같아야 하므로
(JolGSM-vpn-agent/blocklist.go 의 normalizeDomain 과 동일한 규칙)
저장 전에 여기서 한 번 정리한다.
"""

from urllib.parse import urlsplit

_INVALID_CHARS = set(' \t\n\r"\'<>\\')


def normalize_domain(pattern: str) -> str | None:
    """'https://www.youtube.com/watch?v=1' -> 'www.youtube.com'

    정규화할 수 없으면 None을 반환한다.
    """
    if not pattern:
        return None

    value = pattern.strip().lower()
    if not value:
        return None

    # 스킴이 있으면 URL로 파싱해 호스트만 꺼낸다
    if "://" in value:
        parsed = urlsplit(value)
        value = parsed.hostname or value.split("://", 1)[1]

    # 와일드카드 접두사는 떼어낸다 (하위 도메인은 어차피 함께 차단된다)
    if value.startswith("*."):
        value = value[2:]

    # 경로 / 쿼리 / 프래그먼트 제거
    for sep in ("/", "?", "#"):
        if sep in value:
            value = value.split(sep, 1)[0]

    # 사용자 정보 제거
    if "@" in value:
        value = value.rsplit("@", 1)[1]

    # 포트 제거
    if value.count(":") == 1:
        value = value.split(":", 1)[0]

    value = value.strip(".")

    if not value or "." not in value:
        # 점이 없는 값(localhost, 오타)은 차단 대상으로 보지 않는다
        return None
    if any(c in _INVALID_CHARS or not c.isprintable() for c in value):
        return None
    if len(value) > 253:
        return None
    if any(not label or len(label) > 63 for label in value.split(".")):
        return None

    return value
