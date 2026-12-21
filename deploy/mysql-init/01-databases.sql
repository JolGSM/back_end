-- MySQL 컨테이너 7개를 1개로 합치기 위한 초기화 스크립트.
-- 컨테이너당 약 400MB를 먹어서, 7개면 4GB VM 메모리의 절반 이상을 DB가 차지한다.
-- 인스턴스 하나에 데이터베이스를 나눠 담으면 약 2.8GB -> 0.6GB 로 줄어든다.
--
-- 이 파일은 데이터 볼륨이 "비어 있을 때 한 번만" 실행된다.
-- 이미 초기화된 볼륨에 DB를 추가하려면 직접 CREATE DATABASE 해야 한다.

CREATE DATABASE IF NOT EXISTS auth_db     CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS calendar_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS session_db  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS block_db    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS room_db     CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS user_db     CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS ai_db       CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- MYSQL_USER 로 만들어진 계정에 전체 DB 권한을 준다.
-- (MYSQL_DATABASE 로 만든 DB 하나에만 권한이 붙으므로 여기서 확장)
GRANT ALL PRIVILEGES ON `auth_db`.*     TO 'jolgsm'@'%';
GRANT ALL PRIVILEGES ON `calendar_db`.* TO 'jolgsm'@'%';
GRANT ALL PRIVILEGES ON `session_db`.*  TO 'jolgsm'@'%';
GRANT ALL PRIVILEGES ON `block_db`.*    TO 'jolgsm'@'%';
GRANT ALL PRIVILEGES ON `room_db`.*     TO 'jolgsm'@'%';
GRANT ALL PRIVILEGES ON `user_db`.*     TO 'jolgsm'@'%';
GRANT ALL PRIVILEGES ON `ai_db`.*       TO 'jolgsm'@'%';
FLUSH PRIVILEGES;
