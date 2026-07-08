from datetime import date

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
            and s.get("started_at", "")[:10] == str(target_date)
        ])
        execution_rate = (completed_count / planned_count * 100) if planned_count > 0 else 0.0
        return {
            "user_id": user_id,
            "date": target_date,
            "planned_count": planned_count,
            "completed_count": completed_count,
            "execution_rate": round(execution_rate, 2),
        }
