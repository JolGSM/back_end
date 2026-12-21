#!/usr/bin/env bash
# DB VM 에서 실행: 전체 DB 를 덤프해 압축하고 오래된 백업을 지운다.
# 사용: ./backup.sh            (이 디렉터리의 .env 에서 MYSQL root 비밀번호를 읽는다)
# 환경변수: BACKUP_DIR(기본 ./backups), KEEP_DAYS(기본 14), BACKUP_COPY_TO(예: user@host:/backups, 선택)
set -euo pipefail
cd "$(dirname "$0")"

BACKUP_DIR="${BACKUP_DIR:-./backups}"
KEEP_DAYS="${KEEP_DAYS:-14}"
OUT="$BACKUP_DIR/backup_$(date +%F_%H%M).sql.gz"
mkdir -p "$BACKUP_DIR"

# 비밀번호가 프로세스 목록에 보이지 않도록 컨테이너 안의 환경변수를 쓴다.
docker compose exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysqldump --single-transaction --routines --all-databases -uroot' \
  | gzip > "$OUT.tmp"
mv "$OUT.tmp" "$OUT"  # 덤프가 끝까지 성공한 경우에만 파일이 생기게 한다
echo "backup ok: $OUT ($(du -h "$OUT" | cut -f1))"

if [ -n "${BACKUP_COPY_TO:-}" ]; then
  scp -q "$OUT" "$BACKUP_COPY_TO" && echo "copied to $BACKUP_COPY_TO"
fi

find "$BACKUP_DIR" -name 'backup_*.sql.gz' -mtime +"$KEEP_DAYS" -delete
