from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,  # 끊어진 유휴 연결로 첫 요청이 실패하는 것을 막는다
    pool_recycle=1800,
    connect_args={"charset": "utf8mb4"} if settings.database_url.startswith("mysql") else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
