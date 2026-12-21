from datetime import date, datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))  # 캘린더 날짜는 KST 기준

class ExecutionService:
    def calculate_execution_rate(
        self,
        user_id: int,
        target_date: date,
        events: list[dict],
        sessions: list[dict],
    ) -> dict:
        planned_count = len(events)
        completed_count = len([
            s for s in sessions
            if s.get("status") == "ended"
            and self._to_date(s.get("ended_at") or s.get("started_at")) == target_date
        ])
        execution_rate = (completed_count / planned_count * 100) if planned_count > 0 else 0.0
        return {
            "user_id": user_id,
            "date": target_date,
            "planned_count": planned_count,
            "completed_count": completed_count,
            "execution_rate": round(min(execution_rate, 100.0), 2),
        }

    def _to_date(self, value: str | None) -> date | None:
        if not value:
            return None
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is None:  # naive 는 UTC 로 간주
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(KST).date()
