from datetime import date
from app.schemas.dashboard import ExecutionRateResponse, ActivityStatsResponse, PatternResponse


class DashboardService:
    def build_execution_rate(self, user_id: int, data: dict) -> ExecutionRateResponse:
        return ExecutionRateResponse(
            user_id=user_id,
            date=date.fromisoformat(data.get("date", str(date.today()))),
            execution_rate=float(data.get("execution_rate", 0.0)),
        )

    def calculate_activity_stats(self, user_id: int, sessions: list[dict]) -> ActivityStatsResponse:
        total_seconds = sum(s.get("total_study_seconds", 0) for s in sessions)
        session_count = len(sessions)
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
            pattern_summary=cv_data.get("pattern_summary", ""),
        )


dashboard_service = DashboardService()
