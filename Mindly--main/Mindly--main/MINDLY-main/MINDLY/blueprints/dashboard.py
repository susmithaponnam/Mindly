from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request, session

import database

dashboard_bp = Blueprint("dashboard", __name__)


# Lines 1-13: Helper to build date ranges used by the dashboard trend cards.
def _date_range(days, today=None):
    if today is None:
        today = datetime.utcnow().date()
    return [(today - timedelta(days=offset)).strftime("%Y-%m-%d") for offset in range(days - 1, -1, -1)]


# Lines 16-88: Combine journals, habits, and assessments into the main dashboard response.
@dashboard_bp.route("/api/dashboard", methods=["GET"])
def dashboard_data():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    user_id = session["user_id"]
    assessments = database.get_assessments(user_id)
    journals = database.get_journals(user_id)
    habits = database.get_habits(user_id)
    habit_logs = database.get_habit_logs(user_id)
    _, sentiment_percentages = database.get_sentiment_summary(user_id)
    habit_summary = database.get_habit_completion_summary(user_id)

    latest_risk = assessments[-1]["risk_level"] if assessments else "Low"
    risk_trend = [{"date": row["date"], "score": row["score"], "risk": row["risk_level"]} for row in assessments[-8:]]

    local_today_str = (request.args.get("today") or "").strip()
    local_today = None
    if local_today_str:
        try:
            local_today = datetime.strptime(local_today_str, "%Y-%m-%d").date()
        except ValueError:
            local_today = None

    seven_days = _date_range(7, today=local_today)
    journal_by_date = {row["date"]: row for row in journals}
    recent_journal_points = [
        row for row in journals
        if row["sentiment"] is not None
    ][-7:]
    mood_scores = [round((row["sentiment"] + 1) * 50) for row in recent_journal_points]
    mood_labels = [row["date"] for row in recent_journal_points]
    mood_entry_count = len(recent_journal_points)

    completions_by_date = {}
    for log in habit_logs:
        completions_by_date.setdefault(log["date"], 0)
        if log["status"] == "Complete":
            completions_by_date[log["date"]] += 1

    completed_today = completions_by_date.get(seven_days[-1], 0)
    habit_completion_rate = habit_summary["completion_rate"]

    correlation = 0
    paired_points = []
    for day, mood in zip(seven_days, mood_scores):
        paired_points.append((mood, completions_by_date.get(day, 0)))
    if paired_points:
        average_mood = sum(point[0] for point in paired_points) / len(paired_points)
        average_completion = sum(point[1] for point in paired_points) / len(paired_points)
        numerator = sum((mood - average_mood) * (completion - average_completion) for mood, completion in paired_points)
        mood_spread = sum((mood - average_mood) ** 2 for mood, _ in paired_points)
        completion_spread = sum((completion - average_completion) ** 2 for _, completion in paired_points)
        if mood_spread and completion_spread:
            correlation = round(numerator / ((mood_spread * completion_spread) ** 0.5), 2)

    best_day = habit_summary["best_day"]
    time_pattern = habit_summary["time_pattern"]
    return jsonify(
        {
            "username": session.get("user_name") or session.get("username"),
            "latest_risk": latest_risk.capitalize(),
            "habit_streak": habit_summary["streak"],
            "completed_today": completed_today,
            "total_habits": len(habits),
            "habit_completion_rate": habit_completion_rate,
            "mood_scores": mood_scores,
            "risk_trend": risk_trend,
            "sentiment_summary": sentiment_percentages,
            "mood_habit_correlation": correlation,
            "best_day_insight": (
                f"You are most productive on {best_day}s."
                if best_day != "Not enough data"
                else "Keep tracking to unlock your best day insight."
            ),
            "time_pattern_insight": (
                f"{time_pattern} habits are skipped more often."
                if time_pattern != "Not enough data"
                else "Track habit timing to uncover weaker windows."
            ),
            "mood_labels": mood_labels,
            "has_mood_data": mood_entry_count > 0,
            "mood_entry_count": mood_entry_count,
        }
    )
