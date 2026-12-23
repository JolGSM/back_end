from datetime import date, datetime, timedelta, timezone
from app.schemas.dashboard import (
    ExecutionRateResponse, ActivityStatsResponse, PatternResponse,
    StreakResponse, BadgeResponse, DailySummary, WeeklyReportResponse,
)

_BADGES_META = [
    (1, "첫 걸음", "첫 세션 완료"),
    (2, "일주일 개근", "7일 연속 세션 완료"),
    (3, "50시간 돌파", "누적 공부 시간 50시간 달성"),
]


KST = timezone(timedelta(hours=9))


def kst_today() -> date:
    return datetime.now(KST).date()


def _kst_date(iso: str) -> date:
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if dt.tzinfo is None:  # naive 는 UTC 로 간주
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(KST).date()


def _fmt_seconds(seconds: int) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m}분 {s}초" if m and s else f"{m}분" if m else f"{s}초"


def _pattern_text(cv: dict) -> str:
    drowsy, distraction = cv.get("drowsy_count") or 0, cv.get("distraction_count") or 0
    if not (drowsy or distraction):
        return ""
    return (f"졸음 {drowsy}회({_fmt_seconds(cv.get('total_drowsy_seconds') or 0)}), "
            f"집중 이탈 {distraction}회({_fmt_seconds(cv.get('total_distraction_seconds') or 0)})가 감지되었습니다.")


class DashboardService:
    def build_execution_rate(self, user_id: int, data: dict) -> ExecutionRateResponse:
        return ExecutionRateResponse(
            user_id=user_id,
            date=date.fromisoformat(data.get("date", str(kst_today()))),
            execution_rate=float(data.get("execution_rate", 0.0)),
        )

    def calculate_activity_stats(self, user_id: int, sessions: list[dict]) -> ActivityStatsResponse:
        # 진행 중/일시정지 세션은 시간이 아직 누적되지 않아 평균을 왜곡하므로 종료된 세션만 센다
        ended = [s for s in sessions if s.get("status") == "ended"]
        total_seconds = sum((s.get("total_study_seconds") or 0) for s in ended)
        session_count = len(ended)
        average = total_seconds / session_count if session_count > 0 else 0.0
        return ActivityStatsResponse(
            user_id=user_id,
            total_study_seconds=total_seconds,
            session_count=session_count,
            average_study_seconds=round(average, 2),
        )

    def extract_pattern(self, user_id: int, cv_data: dict) -> PatternResponse:
        return PatternResponse(
            user_id=user_id,
            pattern_summary=cv_data.get("pattern_summary") or _pattern_text(cv_data),
        )

    def calculate_streak(self, user_id: int, sessions: list[dict]) -> StreakResponse:
        ended_dates = sorted(set(
            _kst_date(s["ended_at"])
            for s in sessions
            if s.get("status") == "ended" and s.get("ended_at")
        ), reverse=True)

        if not ended_dates:
            return StreakResponse(user_id=user_id, current_streak=0, longest_streak=0, last_session_date=None)

        today = kst_today()
        current = 0
        if ended_dates[0] >= today - timedelta(days=1):
            current = 1
            for i in range(1, len(ended_dates)):
                if (ended_dates[i - 1] - ended_dates[i]).days == 1:
                    current += 1
                else:
                    break

        longest = 1
        run = 1
        for i in range(1, len(ended_dates)):
            if (ended_dates[i - 1] - ended_dates[i]).days == 1:
                run += 1
                longest = max(longest, run)
            else:
                run = 1

        return StreakResponse(
            user_id=user_id,
            current_streak=current,
            longest_streak=longest,
            last_session_date=ended_dates[0],
        )

    def calculate_badges(self, user_id: int, sessions: list[dict]) -> list[BadgeResponse]:
        ended = sorted(
            [s for s in sessions if s.get("status") == "ended" and s.get("ended_at")],
            key=lambda s: s["ended_at"],
        )
        total_seconds = sum((s.get("total_study_seconds") or 0) for s in ended)
        streak = self.calculate_streak(user_id, sessions)

        results = []

        # 첫 걸음
        if ended:
            achieved_at = datetime.fromisoformat(ended[0]["ended_at"].replace("Z", "+00:00"))
            results.append(BadgeResponse(badge_id=1, name="첫 걸음", description="첫 세션 완료",
                                         achieved=True, achieved_at=achieved_at))
        else:
            results.append(BadgeResponse(badge_id=1, name="첫 걸음", description="첫 세션 완료",
                                         achieved=False, achieved_at=None))

        # 일주일 개근
        results.append(BadgeResponse(badge_id=2, name="일주일 개근", description="7일 연속 세션 완료",
                                     achieved=streak.longest_streak >= 7, achieved_at=None))

        # 50시간 돌파
        results.append(BadgeResponse(badge_id=3, name="50시간 돌파", description="누적 공부 시간 50시간 달성",
                                     achieved=total_seconds >= 50 * 3600, achieved_at=None))

        return results

    def calculate_weekly_report(
        self,
        user_id: int,
        sessions: list[dict],
        start_date: date,
        daily_exec: dict[str, float],
        drowsy_count: int,
        distraction_count: int,
    ) -> WeeklyReportResponse:
        end_date = start_date + timedelta(days=6)

        week_sessions = [
            s for s in sessions
            if s.get("ended_at") and start_date <= _kst_date(s["ended_at"]) <= end_date
        ]
        total_seconds = sum((s.get("total_study_seconds") or 0) for s in week_sessions)
        session_count = len(week_sessions)

        daily_study: dict[str, int] = {}
        for s in week_sessions:
            d = str(_kst_date(s["ended_at"]))
            daily_study[d] = daily_study.get(d, 0) + (s.get("total_study_seconds") or 0)

        daily_summary = []
        exec_rates = []
        for i in range(7):
            d = start_date + timedelta(days=i)
            d_str = str(d)
            exec_rate = daily_exec.get(d_str, 0.0)
            exec_rates.append(exec_rate)
            daily_summary.append(DailySummary(
                date=d,
                study_seconds=daily_study.get(d_str, 0),
                execution_rate=exec_rate,
            ))

        avg_exec = round(sum(exec_rates) / len(exec_rates), 1) if exec_rates else 0.0
        streak = self.calculate_streak(user_id, sessions)

        return WeeklyReportResponse(
            start_date=start_date,
            end_date=end_date,
            total_study_seconds=total_seconds,
            session_count=session_count,
            average_execution_rate=avg_exec,
            current_streak=streak.current_streak,
            drowsy_count=drowsy_count,
            distraction_count=distraction_count,
            daily_summary=daily_summary,
        )


dashboard_service = DashboardService()
