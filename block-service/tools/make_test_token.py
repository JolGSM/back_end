"""테스트용 JWT 액세스 토큰 발급.

인증이 DataGSM OAuth 전용이라 로컬에서는 로그인 플로우를 돌리기 어렵다.
block-service 가 쓰는 것과 같은 비밀키로 토큰을 직접 만들어 테스트한다.

사용법:
    python tools/make_test_token.py            # user_id=1, 12시간 유효
    python tools/make_test_token.py 7 48       # user_id=7, 48시간 유효
"""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jose import jwt

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


def read_secret() -> str:
    if not ENV_PATH.exists():
        sys.exit(f"{ENV_PATH} 가 없습니다. .env.example 를 복사해 만드세요.")

    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("JWT_SECRET_KEY="):
            secret = line.split("=", 1)[1].strip().strip('"').strip("'")
            if secret:
                return secret
    sys.exit(f"{ENV_PATH} 에 JWT_SECRET_KEY 가 없습니다.")


def main() -> None:
    user_id = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    hours = int(sys.argv[2]) if len(sys.argv) > 2 else 12

    token = jwt.encode(
        {
            "user_id": user_id,
            "exp": datetime.now(timezone.utc) + timedelta(hours=hours),
        },
        read_secret(),
        algorithm="HS256",
    )
    print(token)


if __name__ == "__main__":
    main()
