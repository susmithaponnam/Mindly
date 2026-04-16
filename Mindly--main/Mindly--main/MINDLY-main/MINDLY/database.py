import json
import os
import re
from datetime import datetime, timedelta

import bcrypt
from pymongo import ASCENDING, DESCENDING, MongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError

# Lines 1-18: Set up shared paths and MongoDB connection defaults for the whole application.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _default_data_dir():
    if os.environ.get("DATA_DIR"):
        return os.environ["DATA_DIR"]
    if os.environ.get("VERCEL"):
        return os.path.join("/tmp", "mindly")
    return BASE_DIR


DATA_DIR = _default_data_dir()
os.makedirs(DATA_DIR, exist_ok=True)
MONGODB_URI = os.environ.get("MONGODB_URI", "mongodb://localhost:27017/")
MONGODB_DB_NAME = os.environ.get("MONGODB_DB_NAME", "mindly")

_mongo_client = None
_db = None


# Lines 27-45: Create and reuse the MongoDB client, selected database, and collection handles.
def _get_client():
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = MongoClient(MONGODB_URI)
    return _mongo_client


def _get_db():
    global _db
    if _db is None:
        _db = _get_client()[MONGODB_DB_NAME]
    return _db


def _collection(name):
    return _get_db()[name]


def _timestamp_now():
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


# Lines 53-69: Normalize MongoDB documents by removing the internal _id field from API responses.
def _row(document):
    if not document:
        return None
    result = dict(document)
    result.pop("_id", None)
    return result


def _rows(documents):
    return [_row(document) for document in documents]


def _next_id(counter_name):
    counter = _collection("counters").find_one_and_update(
        {"_id": counter_name},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return counter["seq"]


# Lines 72-79: Maintain auto-increment style counters used as app-facing numeric IDs.
def _ensure_counter_seed(counter_name, collection_name):
    if _collection("counters").find_one({"_id": counter_name}):
        return
    latest = _collection(collection_name).find_one(sort=[("id", DESCENDING)])
    seed = latest["id"] if latest and latest.get("id") else 0
    _collection("counters").update_one({"_id": counter_name}, {"$set": {"seq": seed}}, upsert=True)


def _hash_password(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _check_password(password, hashed_password):
    return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))


def _regex_filter(value):
    return {"$regex": re.escape(value.strip()), "$options": "i"}


# Lines 82-102: Shared helpers for password hashing and case-insensitive admin search filters.
def _contains_search_filter(search, fields):
    if not search:
        return {}
    regex = _regex_filter(search)
    return {"$or": [{field: regex} for field in fields]}


def init_db():
    db = _get_db()
    db.command("ping")

    _collection("users").create_index([("username", ASCENDING)], unique=True)
    _collection("journals").create_index([("user_id", ASCENDING), ("date", ASCENDING)], unique=True)
    _collection("habit_logs").create_index([("habit_id", ASCENDING), ("date", ASCENDING)], unique=True)
    _collection("habits").create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    _collection("reminders").create_index([("user_id", ASCENDING), ("date", ASCENDING), ("time", ASCENDING)])
    _collection("assessments").create_index([("user_id", ASCENDING), ("date", ASCENDING), ("id", ASCENDING)])
    _collection("booking_requests").create_index([("created_at", DESCENDING), ("id", DESCENDING)])
    _collection("contact_messages").create_index([("created_at", DESCENDING), ("id", DESCENDING)])
    _collection("admin_audit_logs").create_index([("created_at", DESCENDING), ("id", DESCENDING)])

    counter_map = {
        "users": "users",
        "journals": "journals",
        "habits": "habits",
        "habit_logs": "habit_logs",
        "reminders": "reminders",
        "assessments": "assessments",
        "booking_requests": "booking_requests",
        "contact_messages": "contact_messages",
        "admin_audit_logs": "admin_audit_logs",
    }
    for counter_name, collection_name in counter_map.items():
        _ensure_counter_seed(counter_name, collection_name)


# Lines 125-173: User account storage, authentication lookup, and profile update operations.
def add_user(name, username, password, email, date_of_birth):
    try:
        _collection("users").insert_one(
            {
                "id": _next_id("users"),
                "name": name,
                "username": username,
                "password": _hash_password(password),
                "email": email,
                "date_of_birth": date_of_birth,
                "created_at": _timestamp_now(),
            }
        )
        return True
    except DuplicateKeyError:
        return False


def get_user(username, password):
    user = _row(_collection("users").find_one({"username": username}))
    if user and _check_password(password, user["password"]):
        return user
    return None


def get_user_by_id(user_id):
    return _row(_collection("users").find_one({"id": user_id}))


def update_user_info(user_id, name, username, email, date_of_birth):
    try:
        result = _collection("users").update_one(
            {"id": user_id},
            {
                "$set": {
                    "name": name,
                    "username": username,
                    "email": email,
                    "date_of_birth": date_of_birth,
                }
            },
        )
        return result.matched_count == 1
    except DuplicateKeyError:
        return False


# Lines 176-213: Journal entry upsert logic including emotion metadata and image path persistence.
def add_journal(user_id, date, text, emotion, sentiment, img1, img2, img3, remove_images=None, emotion_confidence=None, emotion_source=None):
    remove_images = set(remove_images or [])
    existing = _row(_collection("journals").find_one({"user_id": user_id, "date": date}))
    if existing:
        _collection("journals").update_one(
            {"id": existing["id"]},
            {
                "$set": {
                    "journal_text": text,
                    "emotion": emotion,
                    "emotion_confidence": emotion_confidence,
                    "emotion_source": emotion_source,
                    "sentiment": sentiment,
                    "image1": img1 or ("" if 1 in remove_images else existing.get("image1") or ""),
                    "image2": img2 or ("" if 2 in remove_images else existing.get("image2") or ""),
                    "image3": img3 or ("" if 3 in remove_images else existing.get("image3") or ""),
                }
            },
        )
    else:
        _collection("journals").insert_one(
            {
                "id": _next_id("journals"),
                "user_id": user_id,
                "date": date,
                "journal_text": text,
                "emotion": emotion,
                "emotion_confidence": emotion_confidence,
                "emotion_source": emotion_source,
                "sentiment": sentiment,
                "image1": img1,
                "image2": img2,
                "image3": img3,
                "created_at": _timestamp_now(),
            }
        )
    return True


def get_journals(user_id):
    rows = _collection("journals").find({"user_id": user_id}).sort([("date", ASCENDING), ("id", ASCENDING)])
    return _rows(rows)


def get_journal_by_date(user_id, date):
    return _row(_collection("journals").find_one({"user_id": user_id, "date": date}))


# Lines 216-290: Habit creation, retrieval, logging, and deletion across habits and habit_logs collections.
def add_habit(user_id, name, freq, goal, time_of_day, start_date, reminder_time):
    habit_id = _next_id("habits")
    _collection("habits").insert_one(
        {
            "id": habit_id,
            "user_id": user_id,
            "name": name,
            "frequency": freq,
            "goal": goal,
            "time_of_day": time_of_day,
            "start_date": start_date,
            "reminder_time": reminder_time,
            "archived": 0,
            "created_at": _timestamp_now(),
        }
    )
    return habit_id


def get_habits(user_id):
    rows = _collection("habits").find({"user_id": user_id, "archived": 0}).sort([("created_at", DESCENDING), ("id", DESCENDING)])
    return _rows(rows)


def log_habit(habit_id, date, status):
    existing = _row(_collection("habit_logs").find_one({"habit_id": habit_id, "date": date}))
    if existing:
        _collection("habit_logs").update_one({"id": existing["id"]}, {"$set": {"status": status}})
    else:
        _collection("habit_logs").insert_one(
            {
                "id": _next_id("habit_logs"),
                "habit_id": habit_id,
                "date": date,
                "status": status,
            }
        )
    return True


def get_habit_logs(user_id):
    habits = {row["id"]: row for row in get_habits(user_id)}
    if not habits:
        return []
    logs = _rows(_collection("habit_logs").find({"habit_id": {"$in": list(habits)}}))
    result = []
    for log in logs:
        habit = habits.get(log["habit_id"])
        if not habit:
            continue
        result.append(
            {
                "habit_id": habit["id"],
                "habit_name": habit["name"],
                "time_of_day": habit.get("time_of_day"),
                "date": log["date"],
                "status": log["status"],
            }
        )
    result.sort(key=lambda row: (row["date"], row["habit_id"]))
    return result


def delete_habit(habit_id):
    _collection("habit_logs").delete_many({"habit_id": habit_id})
    _collection("habits").delete_one({"id": habit_id})


# Lines 293-318: Reminder CRUD helpers for the reminders collection.
def add_reminder(user_id, title, date, time):
    reminder_id = _next_id("reminders")
    _collection("reminders").insert_one(
        {
            "id": reminder_id,
            "user_id": user_id,
            "title": title,
            "date": date,
            "time": time,
            "status": "pending",
        }
    )
    return reminder_id


def get_reminders(user_id):
    rows = _collection("reminders").find({"user_id": user_id}).sort([("date", ASCENDING), ("time", ASCENDING), ("id", ASCENDING)])
    return _rows(rows)


def check_reminder(reminder_id):
    _collection("reminders").update_one({"id": reminder_id}, {"$set": {"status": "done"}})


def delete_reminder(reminder_id):
    _collection("reminders").delete_one({"id": reminder_id})


# Lines 321-347: Assessment persistence and sentiment summary aggregation for dashboards and analytics.
def add_assessment(user_id, date, score, risk_level, phq9_score=0, gad7_score=0, answers=None, note=""):
    _collection("assessments").insert_one(
        {
            "id": _next_id("assessments"),
            "user_id": user_id,
            "date": date,
            "score": score,
            "risk_level": risk_level,
            "assessment_type": "combined",
            "phq9_score": phq9_score,
            "gad7_score": gad7_score,
            "answers_json": json.dumps(answers or {}),
            "recommendation_note": note,
        }
    )


def get_assessments(user_id, limit=60):
    rows = _rows(_collection("assessments").find({"user_id": user_id}))
    rows.sort(key=lambda row: (row.get("date", ""), row.get("id", 0)))
    return rows[:limit]


def get_sentiment_summary(user_id):
    journals = get_journals(user_id)
    summary = {"Positive": 0, "Negative": 0, "Neutral": 0}
    for journal in journals:
        sentiment = journal.get("sentiment")
        if sentiment is None:
            continue
        if sentiment > 0.15:
            summary["Positive"] += 1
        elif sentiment < -0.15:
            summary["Negative"] += 1
        else:
            summary["Neutral"] += 1
    total = sum(summary.values())
    percentages = {
        "positive": round(summary["Positive"] * 100 / total, 2) if total else 0,
        "negative": round(summary["Negative"] * 100 / total, 2) if total else 0,
        "neutral": round(summary["Neutral"] * 100 / total, 2) if total else 0,
    }
    return summary, percentages


# Lines 350-438: Build habit completion analytics such as streaks, best day, and weaker time patterns.
def get_habit_completion_summary(user_id, days=30):
    habits = get_habits(user_id)
    logs = get_habit_logs(user_id)
    if not habits:
        return {
            "completion_rate": 0,
            "consistency_score": 0,
            "best_day": "Not enough data",
            "worst_day": "Not enough data",
            "time_pattern": "Not enough data",
            "streak": 0,
            "total_completions": 0,
        }

    cutoff = (datetime.utcnow() - timedelta(days=days - 1)).strftime("%Y-%m-%d")
    recent_logs = [log for log in logs if log["date"] >= cutoff]
    if not recent_logs:
        return {
            "completion_rate": 0,
            "consistency_score": 0,
            "best_day": "Not enough data",
            "worst_day": "Not enough data",
            "time_pattern": "Not enough data",
            "streak": 0,
            "total_completions": 0,
        }

    total_logs = len(recent_logs)
    completions = [log for log in recent_logs if log["status"] == "Complete"]
    completion_rate = round(len(completions) * 100 / total_logs, 2) if total_logs else 0

    day_scores = {}
    time_scores = {}
    for log in recent_logs:
        weekday = datetime.strptime(log["date"], "%Y-%m-%d").strftime("%A")
        day_scores.setdefault(weekday, {"Complete": 0, "Skip": 0, "Fail": 0})
        day_scores[weekday][log["status"]] += 1
        time_scores.setdefault(log["time_of_day"] or "Anytime", {"Complete": 0, "Skip": 0, "Fail": 0})
        time_scores[log["time_of_day"] or "Anytime"][log["status"]] += 1

    def ratio(score_map, key):
        bucket = score_map[key]
        total = sum(bucket.values())
        return bucket["Complete"] / total if total else 0

    best_day = max(day_scores, key=lambda key: ratio(day_scores, key)) if day_scores else "Not enough data"
    worst_day = min(day_scores, key=lambda key: ratio(day_scores, key)) if day_scores else "Not enough data"
    weakest_time = min(time_scores, key=lambda key: ratio(time_scores, key)) if time_scores else "Not enough data"

    completion_dates = sorted({log["date"] for log in completions}, reverse=True)
    streak = 0
    cursor = datetime.utcnow().date()
    completion_set = {datetime.strptime(date, "%Y-%m-%d").date() for date in completion_dates}
    while cursor in completion_set:
        streak += 1
        cursor -= timedelta(days=1)

    active_days = len({log["date"] for log in recent_logs})
    consistency_score = round((len(completion_dates) / active_days) * 100, 2) if active_days else 0

    return {
        "completion_rate": completion_rate,
        "consistency_score": consistency_score,
        "best_day": best_day,
        "worst_day": worst_day,
        "time_pattern": weakest_time,
        "streak": streak,
        "total_completions": len(completions),
    }


# Lines 441-476: Store booking requests submitted from the booking page.
def add_booking_request(
    name,
    email,
    phone,
    service_type,
    support_need=None,
    preferred_mode=None,
    preferred_time=None,
    notes=None,
    provider_name=None,
    provider_role=None,
    provider_address=None,
    provider_maps_url=None,
):
    _collection("booking_requests").insert_one(
        {
            "id": _next_id("booking_requests"),
            "name": name,
            "email": email,
            "phone": phone,
            "service_type": service_type,
            "support_need": support_need,
            "preferred_mode": preferred_mode,
            "preferred_time": preferred_time,
            "notes": notes,
            "provider_name": provider_name,
            "provider_role": provider_role,
            "provider_address": provider_address,
            "provider_maps_url": provider_maps_url,
            "status": "new",
            "admin_note": None,
            "created_at": _timestamp_now(),
        }
    )


# Lines 479-555: Admin-facing user, booking, and assessment list queries with filtering and pagination support.
def get_admin_overview():
    counts = {}
    for table in ["users", "journals", "habits", "assessments", "booking_requests", "reminders", "contact_messages", "admin_audit_logs"]:
        counts[table] = _collection(table).count_documents({})
    return counts


def get_all_users(limit=200, offset=0, search=""):
    query = _contains_search_filter(search, ["name", "username", "email"])
    rows = _collection("users").find(query).sort([("id", DESCENDING)]).skip(offset).limit(limit)
    return _rows(rows)


def count_users(search=""):
    query = _contains_search_filter(search, ["name", "username", "email"])
    return _collection("users").count_documents(query)


def get_booking_requests(limit=200, offset=0, status="", service_type="", search=""):
    query = {}
    if status:
        query["status"] = status
    if service_type:
        query["service_type"] = service_type
    if search:
        query.update(_contains_search_filter(search, ["name", "email", "phone", "notes", "provider_name", "provider_address"]))
    rows = (
        _collection("booking_requests")
        .find(query)
        .sort([("created_at", DESCENDING), ("id", DESCENDING)])
        .skip(offset)
        .limit(limit)
    )
    return _rows(rows)


def count_booking_requests(status="", service_type="", search=""):
    query = {}
    if status:
        query["status"] = status
    if service_type:
        query["service_type"] = service_type
    if search:
        query.update(_contains_search_filter(search, ["name", "email", "phone", "notes", "provider_name", "provider_address"]))
    return _collection("booking_requests").count_documents(query)


def _filtered_assessments_with_users(risk_level="", search="", date_from="", date_to=""):
    query = {}
    if risk_level:
        query["risk_level"] = risk_level
    if date_from or date_to:
        query["date"] = {}
        if date_from:
            query["date"]["$gte"] = date_from
        if date_to:
            query["date"]["$lte"] = date_to

    assessments = _rows(_collection("assessments").find(query))
    users = {row["id"]: row for row in _rows(_collection("users").find({}, {"id": 1, "name": 1, "username": 1}))}
    search_lower = search.strip().lower()
    rows = []
    for assessment in assessments:
        user = users.get(assessment["user_id"])
        if not user:
            continue
        if search_lower:
            haystack = f"{user.get('name', '')} {user.get('username', '')}".lower()
            if search_lower not in haystack:
                continue
        rows.append(
            {
                "id": assessment["id"],
                "date": assessment["date"],
                "score": assessment["score"],
                "risk_level": assessment["risk_level"],
                "phq9_score": assessment.get("phq9_score", 0),
                "gad7_score": assessment.get("gad7_score", 0),
                "user_name": user.get("name"),
                "username": user.get("username"),
            }
        )
    rows.sort(key=lambda row: (row["date"], row["id"]), reverse=True)
    return rows


def get_recent_assessments_admin(limit=100, offset=0, risk_level="", search="", date_from="", date_to=""):
    rows = _filtered_assessments_with_users(risk_level=risk_level, search=search, date_from=date_from, date_to=date_to)
    return rows[offset: offset + limit]


def count_assessments_admin(risk_level="", search="", date_from="", date_to=""):
    return len(_filtered_assessments_with_users(risk_level=risk_level, search=search, date_from=date_from, date_to=date_to))


# Lines 558-612: Contact message storage and admin status update operations for support inbox workflows.
def add_contact_message(name, email, message):
    _collection("contact_messages").insert_one(
        {
            "id": _next_id("contact_messages"),
            "name": name,
            "email": email,
            "message": message,
            "status": "new",
            "admin_note": None,
            "created_at": _timestamp_now(),
        }
    )


def get_contact_messages(limit=100, offset=0, status="", search=""):
    query = {}
    if status:
        query["status"] = status
    if search:
        query.update(_contains_search_filter(search, ["name", "email", "message"]))
    rows = (
        _collection("contact_messages")
        .find(query)
        .sort([("created_at", DESCENDING), ("id", DESCENDING)])
        .skip(offset)
        .limit(limit)
    )
    return _rows(rows)


def count_contact_messages(status="", search=""):
    query = {}
    if status:
        query["status"] = status
    if search:
        query.update(_contains_search_filter(search, ["name", "email", "message"]))
    return _collection("contact_messages").count_documents(query)


def update_booking_request_admin(booking_id, status, admin_note):
    _collection("booking_requests").update_one({"id": booking_id}, {"$set": {"status": status, "admin_note": admin_note}})


def update_contact_message_admin(contact_id, status, admin_note):
    _collection("contact_messages").update_one({"id": contact_id}, {"$set": {"status": status, "admin_note": admin_note}})


# Lines 615-655: Admin audit logging and detailed user drill-down queries for the admin dashboard.
def add_admin_audit_log(admin_username, action, target_type=None, target_id=None, details=None):
    _collection("admin_audit_logs").insert_one(
        {
            "id": _next_id("admin_audit_logs"),
            "admin_username": admin_username,
            "action": action,
            "target_type": target_type,
            "target_id": target_id,
            "details": details,
            "created_at": _timestamp_now(),
        }
    )


def get_admin_audit_logs(limit=100, offset=0):
    rows = (
        _collection("admin_audit_logs")
        .find({})
        .sort([("created_at", DESCENDING), ("id", DESCENDING)])
        .skip(offset)
        .limit(limit)
    )
    return _rows(rows)


def get_user_admin_detail(user_id):
    user = get_user_by_id(user_id)
    if not user:
        return None

    recent_journals = _rows(
        _collection("journals")
        .find({"user_id": user_id}, {"date": 1, "emotion": 1, "sentiment": 1, "journal_text": 1, "id": 1})
        .sort([("date", DESCENDING), ("id", DESCENDING)])
        .limit(5)
    )
    assessments = _rows(
        _collection("assessments")
        .find(
            {"user_id": user_id},
            {"date": 1, "score": 1, "risk_level": 1, "phq9_score": 1, "gad7_score": 1, "recommendation_note": 1, "id": 1},
        )
        .sort([("date", DESCENDING), ("id", DESCENDING)])
        .limit(5)
    )

    return {
        "user": user,
        "summary": {
            "journals_count": _collection("journals").count_documents({"user_id": user_id}),
            "habits_count": _collection("habits").count_documents({"user_id": user_id, "archived": 0}),
            "reminders_count": _collection("reminders").count_documents({"user_id": user_id}),
        },
        "recent_journals": recent_journals,
        "recent_assessments": assessments,
    }


if __name__ == "__main__":
    init_db()
    print("MongoDB initialized.")
