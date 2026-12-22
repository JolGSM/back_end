# JolGSM 프론트엔드 (Next.js 16)
#
# next.config.ts 에 output: 'standalone' 이 없어서 런타임에 node_modules 가 필요하다.
# 이미지가 커지므로(수백 MB) 디스크 20GB 환경에서는 주기적으로
#   docker image prune -f
# 를 돌려야 한다.
#
# 이미지를 더 줄이려면 next.config.ts 에 output: 'standalone' 을 추가하면 된다
# (애플리케이션 코드라 여기서는 건드리지 않았다). 그러면 150MB 수준으로 줄어든다.

# ---------- 1) 의존성 ----------
FROM node:22-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

# ---------- 2) 빌드 ----------
FROM node:22-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
# NEXT_PUBLIC_* 는 이 시점에 코드에 박힌다.
# API_URL 은 비워서 상대경로로 호출하게 둔다 (Caddy 가 같은 오리진에서 프록시).
# 웹소켓은 gateway 가 중계하지 않아 Caddy 의 /ws/rooms/* 로 붙는다.
# useRoomSocket 이 {WS_URL}/rooms/{id}/ws 로 만들므로 /ws 까지만 지정.
ARG NEXT_PUBLIC_WS_URL=wss://jolgsm.https.gsmsv.site/ws
ENV NEXT_PUBLIC_WS_URL=$NEXT_PUBLIC_WS_URL
# 졸음·딴짓 감지 서버(DB VM)로 가는 /detector/* 프록시 대상 (next.config.ts rewrites)
ARG DETECTOR_URL=http://10.0.0.235:8765
ENV DETECTOR_URL=$DETECTOR_URL
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

# ---------- 3) 실행 ----------
FROM node:22-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
ARG DETECTOR_URL=http://10.0.0.235:8765
ENV DETECTOR_URL=$DETECTOR_URL

# 루트로 돌리지 않는다
RUN addgroup -g 1001 -S nodejs && adduser -S nextjs -u 1001

COPY package.json package-lock.json ./
RUN npm ci --omit=dev && npm cache clean --force

COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/next.config.ts ./

USER nextjs
EXPOSE 3000
CMD ["npm", "run", "start"]
