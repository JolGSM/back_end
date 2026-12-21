# block-service 마이그레이션

Alembic 을 쓰지 않고 `Base.metadata.create_all()` 로 테이블을 만들기 때문에,
**모델을 바꿔도 이미 존재하는 테이블에는 반영되지 않는다.**
기존 DB에는 아래 스크립트를 순서대로 직접 적용해야 한다.

| 파일 | 내용 | 적용 여부 |
|---|---|---|
| `001_block_rules_constraints.sql` | `url_pattern` VARCHAR(253) 축소, `(user_id, url_pattern)` UNIQUE 추가 | 미적용 |

## 적용 방법

```powershell
# 적용 전 백업 (권장)
mysqldump -u jolgsm -p block_db > block_db_backup.sql

# 적용
mysql -u jolgsm -p block_db < migrations/001_block_rules_constraints.sql

# 확인
mysql -u jolgsm -p block_db -e "SHOW INDEX FROM block_rules; SHOW COLUMNS FROM block_rules;"
```

## 앞으로

모델을 바꿀 때마다 수작업 SQL을 쌓는 방식은 서비스가 늘수록 깨지기 쉽다.
Alembic 도입을 권장한다 (`alembic init`, `alembic revision --autogenerate`).
