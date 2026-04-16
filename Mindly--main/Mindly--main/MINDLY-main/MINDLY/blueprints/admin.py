import csv
import io
import os

import bcrypt
from flask import Blueprint, Response, jsonify, render_template, request, session

import database

admin_bp = Blueprint("admin", __name__)

# Lines 1-12: Set up the admin blueprint and pagination defaults for admin tables.
PAGE_SIZE = 20


# Lines 15-57: Shared admin helpers for credentials, session checks, pagination, audit logging, and CSV export.
def _admin_credentials():
    username = os.environ.get("ADMIN_USERNAME", "admin")
    password = os.environ.get("ADMIN_PASSWORD", "mindly-admin")
    password_hash = os.environ.get("ADMIN_PASSWORD_HASH", "")
    return username, password, password_hash


def _check_admin_password(password):
    _, expected_password, password_hash = _admin_credentials()
    if password_hash:
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        except ValueError:
            return False
    return password == expected_password


def _is_admin_logged_in():
    return session.get("admin_logged_in") is True


def _require_admin():
    if not _is_admin_logged_in():
        return jsonify({"error": "Unauthorized"}), 401
    return None


def _page():
    try:
        return max(1, int(request.args.get("page", 1)))
    except ValueError:
        return 1


def _pagination_meta(total, page):
    total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    return {"page": page, "page_size": PAGE_SIZE, "total": total, "total_pages": total_pages}


def _audit(action, target_type=None, target_id=None, details=None):
    admin_username = session.get("admin_username", "admin")
    database.add_admin_audit_log(admin_username, action, target_type, target_id, details)


def _csv_response(filename, headers, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    writer.writerows(rows)
    return Response(
        buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# Lines 71-103: Render the admin page and manage admin login/session lifecycle.
@admin_bp.route("/admin", methods=["GET"])
def admin_page():
    return render_template("admin.html")


@admin_bp.route("/api/admin/session", methods=["GET"])
def admin_session():
    return jsonify({"logged_in": _is_admin_logged_in()})


@admin_bp.route("/api/admin/login", methods=["POST"])
def admin_login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    admin_username, _, _ = _admin_credentials()

    if username != admin_username or not _check_admin_password(password):
        return jsonify({"error": "Invalid admin credentials"}), 401

    session["admin_logged_in"] = True
    session["admin_username"] = admin_username
    _audit("login")
    return jsonify({"message": "Admin login successful"})


@admin_bp.route("/api/admin/logout", methods=["POST"])
def admin_logout():
    if _is_admin_logged_in():
        _audit("logout")
    session.pop("admin_logged_in", None)
    session.pop("admin_username", None)
    return jsonify({"message": "Admin logged out"})


# Lines 106-156: Return admin overview counts plus paginated user lists and user detail drill-down data.
@admin_bp.route("/api/admin/overview", methods=["GET"])
def admin_overview():
    unauthorized = _require_admin()
    if unauthorized:
        return unauthorized

    counts = database.get_admin_overview()
    return jsonify({"admin_username": session.get("admin_username"), "counts": counts})


@admin_bp.route("/api/admin/users", methods=["GET"])
def admin_users():
    unauthorized = _require_admin()
    if unauthorized:
        return unauthorized

    search = (request.args.get("search") or "").strip()
    page = _page()
    offset = (page - 1) * PAGE_SIZE
    users = database.get_all_users(limit=PAGE_SIZE, offset=offset, search=search)
    total = database.count_users(search=search)
    return jsonify(
        {
            "items": [
                {
                    "id": row["id"],
                    "name": row["name"],
                    "username": row["username"],
                    "email": row["email"],
                    "created_at": row["created_at"],
                }
                for row in users
            ],
            "pagination": _pagination_meta(total, page),
        }
    )


@admin_bp.route("/api/admin/users/<int:user_id>", methods=["GET"])
def admin_user_detail(user_id):
    unauthorized = _require_admin()
    if unauthorized:
        return unauthorized

    detail = database.get_user_admin_detail(user_id)
    if not detail:
        return jsonify({"error": "User not found"}), 404

    return jsonify(
        {
            "user": {
                "id": detail["user"]["id"],
                "name": detail["user"]["name"],
                "username": detail["user"]["username"],
                "email": detail["user"]["email"],
                "date_of_birth": detail["user"]["date_of_birth"],
                "created_at": detail["user"]["created_at"],
            },
            "summary": detail["summary"],
            "recent_journals": [
                {
                    "date": row["date"],
                    "emotion": row["emotion"],
                    "sentiment": row["sentiment"],
                    "journal_text": row["journal_text"],
                }
                for row in detail["recent_journals"]
            ],
            "recent_assessments": [
                {
                    "date": row["date"],
                    "score": row["score"],
                    "risk_level": row["risk_level"],
                    "phq9_score": row["phq9_score"],
                    "gad7_score": row["gad7_score"],
                    "recommendation_note": row["recommendation_note"],
                }
                for row in detail["recent_assessments"]
            ],
        }
    )


# Lines 189-241: List booking requests and allow admins to update booking status and notes.
@admin_bp.route("/api/admin/bookings", methods=["GET"])
def admin_bookings():
    unauthorized = _require_admin()
    if unauthorized:
        return unauthorized

    page = _page()
    status = (request.args.get("status") or "").strip()
    service_type = (request.args.get("service_type") or "").strip()
    search = (request.args.get("search") or "").strip()
    offset = (page - 1) * PAGE_SIZE
    rows = database.get_booking_requests(PAGE_SIZE, offset, status=status, service_type=service_type, search=search)
    total = database.count_booking_requests(status=status, service_type=service_type, search=search)
    return jsonify(
        {
            "items": [
                {
                    "id": row["id"],
                    "name": row["name"],
                    "email": row["email"],
                    "phone": row["phone"],
                    "service_type": row["service_type"],
                    "support_need": row["support_need"],
                    "preferred_mode": row["preferred_mode"],
                    "preferred_time": row["preferred_time"],
                    "notes": row["notes"],
                    "provider_name": row.get("provider_name"),
                    "provider_role": row.get("provider_role"),
                    "provider_address": row.get("provider_address"),
                    "provider_maps_url": row.get("provider_maps_url"),
                    "status": row["status"],
                    "admin_note": row["admin_note"],
                    "created_at": row["created_at"],
                }
                for row in rows
            ],
            "pagination": _pagination_meta(total, page),
        }
    )


@admin_bp.route("/api/admin/bookings/<int:booking_id>", methods=["PUT"])
def admin_booking_update(booking_id):
    unauthorized = _require_admin()
    if unauthorized:
        return unauthorized

    data = request.get_json(silent=True) or {}
    status = (data.get("status") or "new").strip()
    admin_note = (data.get("admin_note") or "").strip()
    database.update_booking_request_admin(booking_id, status, admin_note)
    _audit("booking_update", "booking", booking_id, f"status={status}")
    return jsonify({"message": "Booking updated"})


# Lines 244-286: List contact messages and allow admins to update support message status and notes.
@admin_bp.route("/api/admin/contacts", methods=["GET"])
def admin_contacts():
    unauthorized = _require_admin()
    if unauthorized:
        return unauthorized

    page = _page()
    status = (request.args.get("status") or "").strip()
    search = (request.args.get("search") or "").strip()
    offset = (page - 1) * PAGE_SIZE
    rows = database.get_contact_messages(limit=PAGE_SIZE, offset=offset, status=status, search=search)
    total = database.count_contact_messages(status=status, search=search)
    return jsonify(
        {
            "items": [
                {
                    "id": row["id"],
                    "name": row["name"],
                    "email": row["email"],
                    "message": row["message"],
                    "status": row["status"],
                    "admin_note": row["admin_note"],
                    "created_at": row["created_at"],
                }
                for row in rows
            ],
            "pagination": _pagination_meta(total, page),
        }
    )


@admin_bp.route("/api/admin/contacts/<int:contact_id>", methods=["PUT"])
def admin_contact_update(contact_id):
    unauthorized = _require_admin()
    if unauthorized:
        return unauthorized

    data = request.get_json(silent=True) or {}
    status = (data.get("status") or "new").strip()
    admin_note = (data.get("admin_note") or "").strip()
    database.update_contact_message_admin(contact_id, status, admin_note)
    _audit("contact_update", "contact", contact_id, f"status={status}")
    return jsonify({"message": "Contact updated"})


# Lines 289-347: Expose assessment tables and audit logs inside the admin dashboard.
@admin_bp.route("/api/admin/assessments", methods=["GET"])
def admin_assessments():
    unauthorized = _require_admin()
    if unauthorized:
        return unauthorized

    page = _page()
    risk_level = (request.args.get("risk_level") or "").strip()
    search = (request.args.get("search") or "").strip()
    date_from = (request.args.get("date_from") or "").strip()
    date_to = (request.args.get("date_to") or "").strip()
    offset = (page - 1) * PAGE_SIZE
    rows = database.get_recent_assessments_admin(PAGE_SIZE, offset, risk_level=risk_level, search=search, date_from=date_from, date_to=date_to)
    total = database.count_assessments_admin(risk_level=risk_level, search=search, date_from=date_from, date_to=date_to)
    return jsonify(
        {
            "items": [
                {
                    "id": row["id"],
                    "date": row["date"],
                    "score": row["score"],
                    "risk_level": row["risk_level"],
                    "phq9_score": row["phq9_score"],
                    "gad7_score": row["gad7_score"],
                    "user_name": row["user_name"],
                    "username": row["username"],
                }
                for row in rows
            ],
            "pagination": _pagination_meta(total, page),
        }
    )


@admin_bp.route("/api/admin/audit", methods=["GET"])
def admin_audit():
    unauthorized = _require_admin()
    if unauthorized:
        return unauthorized

    page = _page()
    offset = (page - 1) * PAGE_SIZE
    rows = database.get_admin_audit_logs(limit=PAGE_SIZE, offset=offset)
    return jsonify(
        {
            "items": [
                {
                    "id": row["id"],
                    "admin_username": row["admin_username"],
                    "action": row["action"],
                    "target_type": row["target_type"],
                    "target_id": row["target_id"],
                    "details": row["details"],
                    "created_at": row["created_at"],
                }
                for row in rows
            ]
        }
    )


# Lines 350-399: Export users, bookings, assessments, and contacts as CSV files for reporting.
@admin_bp.route("/api/admin/export/<string:kind>", methods=["GET"])
def admin_export(kind):
    unauthorized = _require_admin()
    if unauthorized:
        return unauthorized

    if kind == "users":
        rows = database.get_all_users(limit=5000, offset=0, search=(request.args.get("search") or "").strip())
        return _csv_response(
            "mindly-users.csv",
            ["id", "name", "username", "email", "created_at"],
            [[row["id"], row["name"], row["username"], row["email"], row["created_at"]] for row in rows],
        )

    if kind == "bookings":
        rows = database.get_booking_requests(
            limit=5000,
            offset=0,
            status=(request.args.get("status") or "").strip(),
            service_type=(request.args.get("service_type") or "").strip(),
            search=(request.args.get("search") or "").strip(),
        )
        return _csv_response(
            "mindly-bookings.csv",
            ["id", "name", "email", "phone", "service_type", "provider_name", "provider_role", "provider_address", "support_need", "preferred_mode", "preferred_time", "notes", "status", "admin_note", "created_at"],
            [[row["id"], row["name"], row["email"], row["phone"], row["service_type"], row.get("provider_name"), row.get("provider_role"), row.get("provider_address"), row["support_need"], row["preferred_mode"], row["preferred_time"], row["notes"], row["status"], row["admin_note"], row["created_at"]] for row in rows],
        )

    if kind == "assessments":
        rows = database.get_recent_assessments_admin(
            limit=5000,
            offset=0,
            risk_level=(request.args.get("risk_level") or "").strip(),
            search=(request.args.get("search") or "").strip(),
            date_from=(request.args.get("date_from") or "").strip(),
            date_to=(request.args.get("date_to") or "").strip(),
        )
        return _csv_response(
            "mindly-assessments.csv",
            ["id", "date", "user_name", "username", "risk_level", "score", "phq9_score", "gad7_score"],
            [[row["id"], row["date"], row["user_name"], row["username"], row["risk_level"], row["score"], row["phq9_score"], row["gad7_score"]] for row in rows],
        )

    if kind == "contacts":
        rows = database.get_contact_messages(
            limit=5000,
            offset=0,
            status=(request.args.get("status") or "").strip(),
            search=(request.args.get("search") or "").strip(),
        )
        return _csv_response(
            "mindly-contacts.csv",
            ["id", "name", "email", "message", "status", "admin_note", "created_at"],
            [[row["id"], row["name"], row["email"], row["message"], row["status"], row["admin_note"], row["created_at"]] for row in rows],
        )

    return jsonify({"error": "Unknown export type"}), 404
