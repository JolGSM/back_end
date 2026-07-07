"""
테스트용 JWT 토큰을 발급하는 스크립트.
.env의 JWT_SECRET_KEY로 서명하기 때문에, 이 스크립트로 만든 토큰은
block-service의 get_current_user 인증을 그대로 통과합니다.
"""
import os
from jose import jwt
from dotenv import load_dotenv

load_dotenv()

secret_key = os.environ["JWT_SECRET_KEY"]
test_user_id = 1

token = jwt.encode({"user_id": test_user_id}, secret_key, algorithm="HS256")
print(token)
