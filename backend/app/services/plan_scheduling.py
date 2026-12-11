from datetime import date, timedelta

from app.services.workout_engine.constants import DAY_LABELS


def schedule_session_dates(day_labels: list[str], start: date | None = None) -> list[date]:
    anchor = start or date.today()
    week_start = anchor - timedelta(days=anchor.weekday())
    dates: list[date] = []
    for label in day_labels:
        token = label.split("—")[0].strip()
        day_name = token.split()[0] if token else ""
        if day_name in DAY_LABELS:
            idx = DAY_LABELS.index(day_name)
            scheduled = week_start + timedelta(days=idx)
            if scheduled < anchor:
                scheduled += timedelta(days=7)
            dates.append(scheduled)
        else:
            offset = len(dates) * 2
            dates.append(anchor + timedelta(days=offset))
    return dates