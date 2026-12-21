<div align="center">

# ⚙️ JolGSM · Back-end

**공부 세션을 기록하고, 방해 요소를 막고, AI가 하루를 돌아봐 주는 서비스의 백엔드**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![uv](https://img.shields.io/badge/uv-DE5FE9?style=for-the-badge&logo=uv&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-FF6600?style=for-the-badge&logo=rabbitmq&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)

[🚀 대시보드 바로가기](https://jolgsm.https.gsmsv.site/dashboard) · [🏠 JolGSM 조직](https://github.com/JolGSM) · [🎨 Front-end](https://github.com/JolGSM/front_end) · [🤖 AI](https://github.com/JolGSM/ai_dp)

</div>

---

## ✨ 소개

JolGSM은 **공부 세션 관리 플랫폼**입니다. 이 레포는 그 뒤에서 동작하는 마이크로서비스 묶음으로, 인증부터 일정, 세션, 스터디룸, 사이트 차단, AI 피드백까지 하나의 게이트웨이로 제공합니다.

> 서비스 화면은 👉 **[jolgsm.https.gsmsv.site/dashboard](https://jolgsm.https.gsmsv.site/dashboard)** 에서 확인할 수 있어요.

## 🧩 서비스 구성

| 서비스 | 포트 | 역할 |
| --- | :---: | --- |
| `gateway` | 8000 | 모든 요청이 지나가는 단일 진입점 |
| `auth-service` | 8001 | 로그인, 토큰 발급과 갱신 |
| `calendar-service` | 8002 | 일정 관리 |
| `session-service` | 8003 | 공부 세션 시작, 일시정지, 재개, 종료 |
| `execution-service` | 8004 | 계획 실행률 |
| `dashboard-service` | 8005 | 대시보드 통계 |
| `block-service` | 8006 | 공부 중 차단할 사이트 규칙 |
| `room-service` | 8007 | 스터디룸과 채팅 |
| `school-service` | 8008 | 학교 정보 |
| `user-service` | 8009 | 프로필과 친구 |
| `ai-service` | 8010 | 졸음 및 딴짓 기록, Claude 기반 학습 피드백 |

게이트웨이를 제외한 서비스는 `127.0.0.1` 에만 바인딩되어 외부에서 직접 접근할 수 없습니다. 서비스별 MySQL 데이터베이스를 따로 쓰고, 세션 이벤트는 RabbitMQ로 주고받습니다.

## 🗺️ 아키텍처

```text
  Front-end ──▶ gateway :8000 ──┬─▶ auth      ──▶ MySQL
                                ├─▶ calendar  ──▶ MySQL
                                ├─▶ session   ──▶ MySQL ◀──▶ RabbitMQ
                                ├─▶ execution
                                ├─▶ dashboard
                                ├─▶ block     ──▶ MySQL
                                ├─▶ room      ──▶ MySQL
                                ├─▶ school
                                ├─▶ user      ──▶ MySQL
                                └─▶ ai        ──▶ MySQL
```

## 🚀 시작하기

### 요구 사항

- Docker, Docker Compose
- Python (버전은 `.python-version` 참고), [uv](https://docs.astral.sh/uv/)

### 실행

```bash
# 1. 서비스별 .env 파일 준비 (gateway, auth-service, ... 각 폴더)
# 2. 전체 서비스 실행
docker compose up --build
```

| 주소 | 설명 |
| --- | --- |
| `http://localhost:8000` | 게이트웨이 (프론트엔드가 호출하는 주소) |
| `http://localhost:15672` | RabbitMQ 관리 콘솔 |

`.env` 파일에는 비밀 값이 들어가므로 저장소에 올리지 않습니다. DB 비밀번호와 RabbitMQ 계정은 환경 변수(`DB_ROOT_PASSWORD`, `DB_PASSWORD`, `RABBITMQ_USER`, `RABBITMQ_PASSWORD`)로 바꿀 수 있고, 운영 환경에서는 기본값을 반드시 교체하세요.

## 📁 폴더 구조

```text
back_end
├── gateway/              # API 게이트웨이
├── auth-service/
├── calendar-service/
├── session-service/
├── execution-service/
├── dashboard-service/
├── block-service/
├── room-service/
├── school-service/
├── user-service/
├── ai-service/
├── deploy/               # 배포 설정
├── docker-compose.yml
└── pyproject.toml
```

## 🔗 함께 보기

| 레포 | 설명 |
| --- | --- |
| [front_end](https://github.com/JolGSM/front_end) | Next.js 웹 클라이언트 |
| [ai_dp](https://github.com/JolGSM/ai_dp) | 졸음 및 딴짓 감지, LLM 피드백 에이전트 |
| [대시보드](https://jolgsm.https.gsmsv.site/dashboard) | 실제 서비스 화면 |

---

<div align="center">

Made with ☕ by **JolGSM** · [대시보드 열기](https://jolgsm.https.gsmsv.site/dashboard)

</div>
