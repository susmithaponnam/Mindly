from collections import defaultdict
from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request, session

import database

habits_bp = Blueprint("habits", __name__)


# Lines 1-38: Shared date helpers for weekly and monthly habit chart generation.
def _week_dates(reference=None):
    current = reference or datetime.utcnow().date()
    start = current - timedelta(days=current.weekday())
    return [(start + timedelta(days=offset)).strftime("%Y-%m-%d") for offset in range(7)]


def _monthly_series(logs, days=30):
    dates = [(datetime.utcnow().date() - timedelta(days=offset)).strftime("%Y-%m-%d") for offset in range(days - 1, -1, -1)]
    counter = defaultdict(int)
    for log in logs:
        if log["status"] == "Complete":
            counter[log["date"]] += 1
    return {"labels": dates, "data": [counter.get(date, 0) for date in dates]}


def _month_keys(reference=None, months=6):
    current = reference or datetime.utcnow().date().replace(day=1)
    keys = []
    year = current.year
    month = current.month
    for offset in range(months - 1, -1, -1):
        key_month = month - offset
        key_year = year
        while key_month <= 0:
            key_month += 12
            key_year -= 1
        keys.append(f"{key_year:04d}-{key_month:02d}")
    return keys


def _habit_line_series(habits, logs, dates):
    completed_map = {
        (log["habit_id"], log["date"]): 1
        for log in logs
        if log["status"] == "Complete"
    }
    datasets = []
    for habit in habits:
        datasets.append(
            {
                "habit_id": habit["id"],
                "label": habit["name"],
                "data": [completed_map.get((habit["id"], date), 0) for date in dates],
            }
        )
    return datasets


def _habit_monthly_series(habits, logs, month_keys):
    completed_map = defaultdict(int)
    for log in logs:
        if log["status"] != "Complete":
            continue
        month_key = log["date"][:7]
        completed_map[(log["habit_id"], month_key)] += 1

    datasets = []
    for habit in habits:
        datasets.append(
            {
                "habit_id": habit["id"],
                "label": habit["name"],
                "data": [completed_map.get((habit["id"], month_key), 0) for month_key in month_keys],
            }
        )
    return datasets


# Lines 79-123: Create and list user habits from the habits collection.
@habits_bp.route("/api/habits", methods=["GET", "POST"])
def habits():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    user_id = session["user_id"]

    if request.method == "GET":
        rows = database.get_habits(user_id)
        return jsonify(
            [
                {
                    "id": row["id"],
                    "name": row["name"],
                    "freq": row["frequency"],
                    "goal": row["goal"],
                    "time": row["time_of_day"],
                    "start": row["start_date"],
                    "reminder": row["reminder_time"],
                }
                for row in rows
            ]
        )

    data = request.get_json(silent=True) or {}
    if not data.get("name"):
        return jsonify({"error": "Habit name is required"}), 400

    habit_id = database.add_habit(
        user_id,
        data.get("name"),
        data.get("freq"),
        data.get("goal"),
        data.get("time_of_day"),
        data.get("start_date"),
        data.get("reminder_time"),
    )
    return (
        jsonify(
            {
                "message": "Habit added successfully",
                "habit": {
                    "id": habit_id,
                    "name": data.get("name"),
                    "freq": data.get("freq"),
                    "goal": data.get("goal"),
                    "time": data.get("time_of_day"),
                    "start": data.get("start_date"),
                    "reminder": data.get("reminder_time"),
                },
            }
        ),
        201,
    )


# Lines 126-139: Delete a habit and its related tracking history.
@habits_bp.route("/api/habits/<int:habit_id>", methods=["DELETE"])
def delete_habit(habit_id):
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    database.delete_habit(habit_id)
    return jsonify({"message": "Habit deleted"})


# Lines 142-172: Read or update daily habit completion logs for the signed-in user.
@habits_bp.route("/api/habits/log", methods=["GET", "POST"])
def log_habit():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    user_id = session["user_id"]
    if request.method == "GET":
        rows = database.get_habit_logs(user_id)
        return jsonify(
            [
                {
                    "id": row["habit_id"],
                    "name": row["habit_name"],
                    "time_of_day": row["time_of_day"],
                    "date": row["date"],
                    "status": row["status"],
                }
                for row in rows
            ]
        )

    data = request.get_json(silent=True) or {}
    habit_id = data.get("habit_id")
    date = data.get("date")
    status = data.get("status")
    if not all([habit_id, date, status]):
        return jsonify({"error": "Missing log data"}), 400

    database.log_habit(habit_id, date, status)

    return jsonify({"message": "Habit log updated"})


# Lines 175-227: Build weekly and monthly habit analytics, streaks, and heatmap-style summary data.
@habits_bp.route("/api/habits/stats", methods=["GET"])
def habit_stats():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    user_id = session["user_id"]
    logs = database.get_habit_logs(user_id)
    habits = database.get_habits(user_id)
    week_dates = _week_dates()
    weekly_counts = defaultdict(int)
    day_outcomes = defaultdict(lambda: {"Complete": 0, "Skip": 0, "Fail": 0})

    for log in logs:
        if log["status"] == "Complete":
            weekly_counts[log["date"]] += 1
        day_name = datetime.strptime(log["date"], "%Y-%m-%d").strftime("%A")
        day_outcomes[day_name][log["status"]] += 1

    summary = database.get_habit_completion_summary(user_id)
    month_keys = _month_keys()
    month_labels = [
        datetime.strptime(f"{month_key}-01", "%Y-%m-%d").strftime("%b")
        for month_key in month_keys
    ]
    monthly_datasets = _habit_monthly_series(habits, logs, month_keys)

    if day_outcomes:
        def day_rate(day_name):
            values = day_outcomes[day_name]
            total = sum(values.values())
            return values["Complete"] / total if total else 0

        best_day = max(day_outcomes, key=day_rate)
        worst_day = min(day_outcomes, key=day_rate)
    else:
        best_day = "Not enough data"
        worst_day = "Not enough data"

    return jsonify(
        {
            "weekly": {
                "labels": week_dates,
                "data": [weekly_counts.get(date, 0) for date in week_dates],
                "datasets": _habit_line_series(habits, logs, week_dates),
            },
            "monthly": {
                "labels": month_labels,
                "data": [
                    sum(dataset["data"][index] for dataset in monthly_datasets)
                    for index in range(len(month_keys))
                ],
                "datasets": monthly_datasets,
            },
            "streak": summary["streak"],
            "completion_rate": summary["completion_rate"],
            "consistency_score": summary["consistency_score"],
            "best_day": best_day,
            "worst_day": worst_day,
            "total_habits": len(habits),
            "time_pattern": summary["time_pattern"],
            "heatmap": [
                {"date": log["date"], "habit_id": log["habit_id"], "status": log["status"]}
                for log in logs[-120:]
            ],
        }
    )
