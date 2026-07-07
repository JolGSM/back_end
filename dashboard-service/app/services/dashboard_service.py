class DashboardService:
    def calculate_activity_stats(self, sessions: list[dict]) -> dict:
        total_seconds = sum(s.get("total_study_seconds", 0) for s in sessions)
        session_count = len(sessions)
        average = total_seconds / session_count if session_count > 0 else 0.0
        return {
            "total_study_seconds": total_seconds,
            "session_count": session_count,
            "average_study_seconds": round(average, 2),
        }
