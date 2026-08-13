from datetime import date, timedelta


class StreakFeatureMixin:
    def record_completion_and_get_streak(self):
        """Record today's full completion once, then count consecutive days."""
        today = date.today()
        today_text = today.isoformat()
        completed_dates = set(self.config.get("completed_dates", []))

        if today_text not in completed_dates:
            completed_dates.add(today_text)
            # Keep a compact history while retaining more than a full year of streak data.
            cutoff = today - timedelta(days=400)
            completed_dates = {
                value
                for value in completed_dates
                if date.fromisoformat(value) >= cutoff
            }
            self.config["completed_dates"] = sorted(completed_dates)
            self.save_config()

        streak = 0
        cursor = today
        while cursor.isoformat() in completed_dates:
            streak += 1
            cursor -= timedelta(days=1)

        return streak

    def get_display_streak(self):
        """Show the current streak even before today's tasks are completed."""
        completed_dates = set(self.config.get("completed_dates", []))
        today = date.today()

        # 오늘이 아직 미완료라면, 어제까지 이어진 기록을 보여 줍니다.
        cursor = (
            today
            if today.isoformat() in completed_dates
            else today - timedelta(days=1)
        )
        streak = 0

        while cursor.isoformat() in completed_dates:
            streak += 1
            cursor -= timedelta(days=1)

        return streak

    def remove_today_completion_record(self):
        """A new unfinished task means today is no longer fully completed."""
        today_text = date.today().isoformat()
        completed_dates = set(self.config.get("completed_dates", []))
        if today_text not in completed_dates:
            return
        completed_dates.remove(today_text)
        self.config["completed_dates"] = sorted(completed_dates)
        self.save_config()
