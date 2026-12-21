-- 001_block_rules_constraints.sql
--
-- 배경:
--   app/models/block_rule.py 에 UniqueConstraint 를 추가하고 url_pattern 길이를
--   VARCHAR(500) -> VARCHAR(253) (도메인 최대 길이) 으로 줄였다.
--   Base.metadata.create_all() 은 "없는 테이블"만 만들고 기존 테이블은
--   변경하지 않으므로, 이미 만들어진 DB에는 이 스크립트를 직접 적용해야 한다.
--
-- 적용 전 확인 (아래 두 쿼리가 모두 0건이어야 한다):
--
--   SELECT user_id, url_pattern, COUNT(*) AS c
--     FROM block_rules
--    GROUP BY user_id, url_pattern
--   HAVING c > 1;
--
--   SELECT COUNT(*) FROM block_rules WHERE CHAR_LENGTH(url_pattern) > 253;
--
-- 중복이 있으면 UNIQUE 추가가 실패한다. 아래로 오래된 쪽만 남기고 정리한다:
--
--   DELETE b FROM block_rules b
--     JOIN block_rules keep
--       ON keep.user_id = b.user_id
--      AND keep.url_pattern = b.url_pattern
--      AND keep.rule_id < b.rule_id;

START TRANSACTION;

-- 1) 도메인 최대 길이에 맞춰 컬럼 축소
ALTER TABLE block_rules
  MODIFY COLUMN url_pattern VARCHAR(253) NOT NULL;

-- 2) 같은 사용자가 같은 도메인을 중복 등록하지 못하게 막는다
--    (중복 등록은 이제 409 BLOCK_RULE_DUPLICATE 로 응답된다)
ALTER TABLE block_rules
  ADD CONSTRAINT uq_block_rules_user_pattern UNIQUE (user_id, url_pattern);

COMMIT;

-- 되돌리기:
--   ALTER TABLE block_rules DROP INDEX uq_block_rules_user_pattern;
--   ALTER TABLE block_rules MODIFY COLUMN url_pattern VARCHAR(500) NOT NULL;
