import re
from datetime import datetime

from flask import Blueprint, jsonify, request, session

import database

auth_bp = Blueprint("auth", __name__)

# Lines 1-11: Define the authentication blueprint and shared email validation pattern.
EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


# Lines 14-27: Validate signup form fields before creating a new account.
def _validate_signup(data):
    required_fields = ["name", "username", "password", "email", "dob"]
    if not all(data.get(field) for field in required_fields):
        return "All fields are required"
    if not EMAIL_REGEX.match(data["email"]):
        return "Enter a valid email address"
    if len(data["password"]) < 8:
        return "Password must be at least 8 characters"
    try:
        dob = datetime.strptime(data["dob"], "%Y-%m-%d").date()
    except ValueError:
        return "Date of birth is invalid"
    if dob >= datetime.utcnow().date():
        return "Date of birth must be in the past"
    return None


@auth_bp.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"error": "Missing credentials"}), 400

    user = database.get_user(username, password)
    if not user:
        return jsonify({"error": "Invalid username or password"}), 401

    session.clear()
    session.permanent = True
    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    session["username"] = user["username"]
    return jsonify(
        {
            "message": "Login successful",
            "user": {
                "id": user["id"],
                "name": user["name"],
                "username": user["username"],
            },
        }
    )


# Lines 30-57: Authenticate users, create sessions, and return the signed-in profile summary.
@auth_bp.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}
    error = _validate_signup(data)
    if error:
        return jsonify({"error": error}), 400

    success = database.add_user(
        data["name"].strip(),
        data["username"].strip(),
        data["password"],
        data["email"].strip().lower(),
        data["dob"],
    )
    if not success:
        return jsonify({"error": "Username already exists"}), 409
    return jsonify({"message": "Account created successfully"})


# Lines 60-76: Register new users after validation and persist them to MongoDB.
@auth_bp.route("/api/session", methods=["GET"])
def check_session():
    if "user_id" not in session:
        return jsonify({"logged_in": False})

    user = database.get_user_by_id(session["user_id"])
    if not user:
        session.clear()
        return jsonify({"logged_in": False})

    return jsonify(
        {
            "logged_in": True,
            "user": {
                "id": user["id"],
                "name": user["name"],
                "username": user["username"],
            },
        }
    )


# Lines 79-94: Restore an active session by reloading the current user from the database.
@auth_bp.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})


# Lines 97-131: Clear the session on logout and allow users to read or update their profile details.
@auth_bp.route("/api/profile", methods=["GET", "PUT"])
def profile():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    if request.method == "GET":
        user = database.get_user_by_id(session["user_id"])
        if not user:
            return jsonify({"error": "User not found"}), 404
        return jsonify(
            {
                "name": user["name"],
                "username": user["username"],
                "email": user["email"],
                "dob": user["date_of_birth"],
            }
        )

    data = request.get_json(silent=True) or {}
    if data.get("email") and not EMAIL_REGEX.match(data["email"]):
        return jsonify({"error": "Enter a valid email address"}), 400
    success = database.update_user_info(
        session["user_id"],
        (data.get("name") or "").strip(),
        (data.get("username") or "").strip(),
        (data.get("email") or "").strip().lower(),
        data.get("dob"),
    )
    if not success:
        return jsonify({"error": "Failed to update profile"}), 500

    session["user_name"] = data.get("name")
    session["username"] = data.get("username")
    return jsonify({"message": "Profile updated"})
