from datetime import date, timedelta, timezone

KST = timezone(timedelta(hours=9))  # 캘린더 날짜는 KST 기준


class ExecutionService:
    def calculate_execution_rate(self, user_id: int, target_date: date, events: list[dict]) -> dict:
        """그날 일정 중 사용자가 '완료'로 표시한 일정의 비율 (공부한 세션 수와는 무관하다)."""
        planned_count = len(events)
        completed_count = len([e for e in events if e.get("completed")])
        execution_rate = (completed_count / planned_count * 100) if planned_count > 0 else 0.0
        return {
            "user_id": user_id,
            "date": target_date,
            "planned_count": planned_count,
            "completed_count": completed_count,
            "execution_rate": round(min(execution_rate, 100.0), 2),
        }
