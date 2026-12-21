# JolGSM 배포 가이드 (GSM SV 학교 서버 / Ubuntu 22.04)

## 구성

VM 2대로 나눠서 올린다. 각 VM 은 **1 vCPU / 2GB / 20GB** 라 메모리가 빠듯하다.

| VM | 역할 | 실행 | 이름 / 내부 IP (예) |
|---|---|---|---|
| APP | Caddy, 프론트, 백엔드 서비스 11개 | `--profile app` | jolgsm / 10.0.0.233 |
| DB | MySQL(DB 7개 한 인스턴스), RabbitMQ | `--profile db` | jolgsm-db / 10.0.0.235 |

```
브라우저 ─ https://jolgsm.https.gsmsv.site ─ (GSM SV 가 TLS 종단) ─ APP VM :80
   Caddy :80
     /backend/*      → gateway:8000   (접두어 제거)
     /ws/rooms/*     → room-service:8007 (WebSocket)
     그 외           → frontend:3000  (화면 경로 /dashboard 등 포함)
   gateway/서비스 ──(사설 IP)──> DB VM :3306 (MySQL), :5672 (RabbitMQ)
```

- HTTPS 는 GSM SV 콘솔 **HTTPS 탭**에서 `jolgsm` 서브도메인 → 내부 포트 **80** 으로 연결해 둔다.
  그래서 Caddy 는 인증서 없이 평문 HTTP 리버스 프록시만 한다 (ACME 설정 없음).
- 프론트가 API 를 `/backend/*` 로 부르므로 같은 오리진이다 → gateway 에 CORS 가 없어도 된다.
- 주의: `/dashboard`, `/calendar` 같은 **API 경로를 Caddy 에서 gateway 로 직접 보내지 말 것.**
  프론트 화면 경로와 겹쳐서 404 가 난다.
- MySQL/RabbitMQ 는 `docker-compose.yml` 에서 **DB VM 사설 IP 에만** 바인딩한다 (`10.0.0.235:3306`).
  다른 IP 로 바뀌면 compose 의 `ports` 를 고쳐야 한다.

## 1. VM 준비 (두 VM 공통)

```bash
sudo apt update && sudo apt install -y git curl
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER && newgrp docker

# 스왑 (메모리가 빠듯하므로 필수. DB VM 은 2G 로 충분)
sudo fallocate -l 4G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

## 2. DB VM

```bash
mkdir -p ~/app && cd ~/app
git clone https://github.com/JolGSM/back_end.git
cd back_end/deploy
cp .env.example .env && nano .env     # 비밀번호 채우기
docker compose --profile db up -d
docker compose ps                    # mysql, rabbitmq healthy
```

`mysql-init/01-databases.sql` 이 최초 기동 시 DB 7개(auth_db, calendar_db, session_db,
block_db, room_db, user_db, ai_db)와 `jolgsm` 계정 권한을 만든다.

## 3. APP VM

프론트 빌드 컨텍스트가 `../../front_end` 이므로 **두 저장소를 같은 부모 폴더**에 둔다.

```bash
mkdir -p ~/app && cd ~/app
git clone https://github.com/JolGSM/back_end.git
git clone https://github.com/JolGSM/front_end.git
cd back_end/deploy
cp .env.example .env && nano .env    # DB_HOST=<DB VM 사설 IP>
docker compose --profile app up -d --build
```

빌드는 1 vCPU 라 오래 걸린다. 프론트만 다시 빌드하려면:

```bash
docker compose --profile app up -d --build frontend
```

### 환경변수 (`.env`)

| 변수 | 비고 |
|---|---|
| `DB_HOST` | DB VM 사설 IP |
| `JWT_SECRET_KEY` | 모든 서비스가 같은 값. `openssl rand -hex 32` |
| `DB_PASSWORD`, `DB_ROOT_PASSWORD`, `RABBITMQ_PASSWORD` | 두 VM 의 `.env` 에서 같아야 함 |
| `DATAGSM_CLIENT_ID` / `_SECRET` | DataGSM 콘솔 CLIENT 의 값. 로그인 전체가 여기 달림 |
| `DATAGSM_REDIRECT_URI` | `https://jolgsm.https.gsmsv.site/callback`. DataGSM 클라이언트에 **같은 주소를 등록**해야 함 |
| `DATAGSM_API_KEY` | 급식/시간표 (school-service). DataGSM 사이트 APIKEY 메뉴에서 발급. 비면 해당 기능만 동작 안 함 |
| `LIVEKIT_URL` / `LIVEKIT_API_KEY` / `LIVEKIT_API_SECRET` | LiveKit Cloud 프로젝트 값 (room-service). 비면 `/rooms/{id}/join` 이 503 |

> `llm-server` 는 레포에서 삭제되었다(`llm-agent` 연동 준비 중). 그래서 이 배포에는 LLM 서버가 없고,
> `ai-service` 의 LLM 호출은 연동이 끝나기 전까지 동작하지 않는다. 연동 후 compose 에 서비스를 추가한다.

## 4. 확인

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://jolgsm.https.gsmsv.site/                         # 200
curl -s -o /dev/null -w "%{http_code}\n" https://jolgsm.https.gsmsv.site/backend/auth/oauth/url   # 200
curl -s -o /dev/null -w "%{http_code}\n" https://jolgsm.https.gsmsv.site/backend/block-rules      # 401 이면 정상 (인증 필요)
```

## DB 마이그레이션 (Alembic)

auth / block / calendar / room / session / user 서비스는 `migrations/` 로 스키마를 관리한다.
**배포 워크플로우가 컨테이너를 띄운 뒤 `alembic upgrade head` 를 자동으로 실행한다.**
코드가 새 컬럼을 쓰는데 DB 만 안 바뀌면 `Unknown column ...` 으로 500/503 이 나기 때문이다.

처음 한 번은 **이미 만들어진 DB 에 버전 기록(stamp)** 을 남겨야 한다.
(`create_all` 로 만들어진 DB 에 0001 을 다시 돌리면 "table already exists" 로 실패한다.)
배포 로그에 `WARN <서비스>: alembic 버전 기록이 없어 ...` 가 보이면 아래를 실행한다.

```bash
cd ~/app/back_end/deploy
# 서비스별 0001 리비전: auth=a001 block=f001 calendar=e001 room=d001 session=c001 user=b001
docker compose exec -T auth-service alembic stamp a001
docker compose exec -T session-service alembic stamp c001 && docker compose exec -T session-service alembic upgrade head
```

마이그레이션 전에는 DB 백업을 만들어 둔다 (DB VM 에서 `mysqldump`, 아래 운영 메모 참고).

## 운영 메모

- **VM 만료**: GSM SV 는 약 3주마다 "연장"을 눌러야 한다. **APP, DB 두 VM 모두.**
- **디스크 20GB**: 재빌드를 반복하면 찬다. `docker image prune -f`, `docker builder prune -f`
- **메모리**: `free -m`, `docker stats --no-stream`. 서비스별 메모리 제한은 compose 에 있다.
- **백업**: DB VM 에서 `deploy/backup.sh` 를 매일 cron 으로 실행한다. (7개 DB 가 `mysql_data` 볼륨 하나에 있고,
  VM 이 만료되면 볼륨도 사라지므로 **VM 밖으로 복사**해야 의미가 있다.)
  ```bash
  # 매일 03:30 백업, 14일 보관. BACKUP_COPY_TO 에 scp/rsync 대상(다른 호스트)을 지정하면 VM 밖으로도 복사한다.
  30 3 * * * cd /path/to/back_end/deploy && BACKUP_COPY_TO=user@backup-host:/backups ./backup.sh >> /var/log/jolgsm-backup.log 2>&1
  ```
- **복구**: 새 DB VM 에서 `docker compose --profile db up -d` 후
  ```bash
  gunzip -c backup_YYYY-MM-DD.sql.gz | docker compose exec -T mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD"'
  ```
  처음 한 번은 **빈 DB 에 복구가 되는지 반드시 검증**해 둘 것.
- **비밀값**: `.env*` 는 커밋하지 않는다 (`deploy/.gitignore`).
- **보안 헤더/문서 차단**: `Caddyfile` 에서 HSTS, CSP, X-Frame-Options 등을 붙이고
  `/backend/docs`, `/redoc`, `/openapi.json` 을 404 로 막는다. 프론트에 외부 도메인 리소스를
  추가하거나(CDN, 외부 API) 브라우저에서 ONNX/WASM 을 돌리게 되면 CSP(`connect-src`,
  `script-src 'wasm-unsafe-eval'`)를 같이 고쳐야 한다. 화면이 깨지면 브라우저 콘솔의
  `Refused to ...` 메시지가 단서다.
- **Caddyfile 을 고쳤는데 반영이 안 될 때**: 배포의 `git reset --hard` 가 파일을 새로 만들면
  컨테이너가 옛 파일을 붙잡는다. `docker compose restart caddy` (배포 워크플로우가 자동으로 한다).

## 알려진 제약 / 의존

- `requirements.txt` 누락: `auth-service` 의 `httpx`, `room-service` 의 `passlib`/`bcrypt`
  (커밋 `1540378`). 반영 전 클론에서는 두 서비스가 시작하자마자 죽는다.
- 프론트는 `NEXT_PUBLIC_WS_URL` 을 **빌드 시점**에 박는다 (`frontend.Dockerfile` 의 ARG).
  배포 도메인이 바뀌면 프론트를 다시 빌드해야 한다.
- 프론트 빌드 이미지가 크다. `next.config.ts` 에 `output: 'standalone'` 을 추가하면 줄지만
  애플리케이션 코드라 여기서는 손대지 않았다.
- `block-service` 는 `migrations/001` 을 적용해야 유니크 제약이 걸린다.
  **새 DB 를 만드는 경우엔 불필요하다** (`create_all` 이 제약까지 만든다).
