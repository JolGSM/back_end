# JolGSM 배포 가이드 (GSM SV 학교 서버 / Ubuntu 22.04)

## 구성

VM 2대로 나눠서 올린다. 각 VM 은 **1 vCPU / 2GB / 20GB** 라 메모리가 빠듯하다.

| VM | 역할 | 실행 | 이름 / 내부 IP (예) |
|---|---|---|---|
| APP | Caddy, 프론트, 백엔드 서비스 12개 | `--profile app` | jolgsm / 10.0.0.233 |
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
| `NEIS_API_KEY`, `NEIS_SD_SCHUL_CODE` | 급식/시간표 (school-service) |
| `VIDEO_API_KEY` | Daily.co 키 (room-service). 비면 `/rooms/{id}/join` 이 503 |
| `ANTHROPIC_API_KEY` | AI 기능. 비면 AI 만 동작 안 함 |

`LLM_PROVIDER=anthropic` 으로 둔다. `ollama`(exaone 7.8b)는 이 VM 에 안 들어가고,
`llm-server` 는 `ollama|anthropic` 만 지원한다 (Gemini 키는 사용 불가).

## 4. 확인

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://jolgsm.https.gsmsv.site/                         # 200
curl -s -o /dev/null -w "%{http_code}\n" https://jolgsm.https.gsmsv.site/backend/auth/oauth/url   # 200
curl -s -o /dev/null -w "%{http_code}\n" https://jolgsm.https.gsmsv.site/backend/block-rules      # 403 이면 정상 (인증 필요)
```

## 운영 메모

- **VM 만료**: GSM SV 는 약 3주마다 "연장"을 눌러야 한다. **APP, DB 두 VM 모두.**
- **디스크 20GB**: 재빌드를 반복하면 찬다. `docker image prune -f`, `docker builder prune -f`
- **메모리**: `free -m`, `docker stats --no-stream`. 서비스별 메모리 제한은 compose 에 있다.
- **백업**: DB VM 에서
  ```bash
  docker compose exec mysql mysqldump -u root -p --all-databases > backup_$(date +%F).sql
  ```
- **비밀값**: `.env*` 는 커밋하지 않는다 (`deploy/.gitignore`).

## 알려진 제약 / 의존

- `requirements.txt` 누락: `auth-service` 의 `httpx`, `room-service` 의 `passlib`/`bcrypt`
  (커밋 `1540378`). 반영 전 클론에서는 두 서비스가 시작하자마자 죽는다.
- 프론트는 `NEXT_PUBLIC_WS_URL` 을 **빌드 시점**에 박는다 (`frontend.Dockerfile` 의 ARG).
  배포 도메인이 바뀌면 프론트를 다시 빌드해야 한다.
- 프론트 빌드 이미지가 크다. `next.config.ts` 에 `output: 'standalone'` 을 추가하면 줄지만
  애플리케이션 코드라 여기서는 손대지 않았다.
- `block-service` 는 `migrations/001` 을 적용해야 유니크 제약이 걸린다.
  **새 DB 를 만드는 경우엔 불필요하다** (`create_all` 이 제약까지 만든다).
