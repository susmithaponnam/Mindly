import os
from datetime import timedelta

from flask import Flask, Response, jsonify, render_template, request, send_from_directory, session, url_for

import database

# Lines 1-13: Create the Flask app and configure sessions, uploads, and static asset behavior.
app = Flask(__name__, static_folder='static')
app.secret_key = os.environ.get("SECRET_KEY", "mindly-dev-secret-change-me")
app.config['UPLOAD_FOLDER'] = os.environ.get("UPLOAD_FOLDER", os.path.join(database.DATA_DIR, 'media'))
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)
app.config['SESSION_COOKIE_SECURE'] = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
app.config['SESSION_COOKIE_SAMESITE'] = "Lax"
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

from blueprints.auth import auth_bp
from blueprints.journal import journal_bp
from blueprints.habits import habits_bp
from blueprints.dashboard import dashboard_bp
from blueprints.assessment import assessment_bp
from blueprints.analytics import analytics_bp
from blueprints.admin import admin_bp

# Lines 15-29: Initialize MongoDB and register each feature blueprint with the Flask app.
database.init_db()

app.register_blueprint(auth_bp)
app.register_blueprint(journal_bp)
app.register_blueprint(habits_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(assessment_bp)
app.register_blueprint(analytics_bp)
app.register_blueprint(admin_bp)


def _normalized_site_url():
    site_url = (os.environ.get("SITE_URL") or "").strip()
    return site_url.rstrip("/") if site_url else ""


# Lines 32-42: Build canonical/public URLs used by metadata, sitemap, and robots output.
def _public_base_url():
    configured = _normalized_site_url()
    if configured:
        return configured
    return request.url_root.rstrip("/")


@app.context_processor
def inject_site_metadata():
    app_js_path = os.path.join(app.static_folder, "js", "app.js")
    app_js_version = int(os.path.getmtime(app_js_path)) if os.path.exists(app_js_path) else 0
    return {"public_base_url": _public_base_url(), "app_js_version": app_js_version}


# Lines 45-56: Disable browser caching so UI changes and dashboard data stay fresh during local use.
@app.after_request
def add_no_cache_headers(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

@app.route('/')
def index():
    return render_template('index.html')

# Lines 59-68: Serve the public landing page and static legal pages.
@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

@app.route('/terms')
def terms():
    return render_template('terms.html')


@app.route('/robots.txt')
def robots():
    base_url = _public_base_url()
    content = "\n".join(
        [
            "User-agent: *",
            "Allow: /",
            f"Sitemap: {base_url}/sitemap.xml",
        ]
    )
    return Response(content, mimetype="text/plain")


# Lines 71-98: Generate SEO helper files such as robots.txt and sitemap.xml.
@app.route('/sitemap.xml')
def sitemap():
    base_url = _public_base_url()
    pages = [
        ("index", "weekly", "1.0"),
        ("privacy", "yearly", "0.4"),
        ("terms", "yearly", "0.4"),
    ]
    xml = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for endpoint, changefreq, priority in pages:
        xml.extend(
            [
                "  <url>",
                f"    <loc>{base_url}{url_for(endpoint)}</loc>",
                f"    <changefreq>{changefreq}</changefreq>",
                f"    <priority>{priority}</priority>",
                "  </url>",
            ]
        )
    xml.append("</urlset>")
    return Response("\n".join(xml), mimetype="application/xml")

@app.route('/media/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# Lines 101-118: Create, list, update, and delete reminder records for the signed-in user.
@app.route('/api/reminders', methods=['GET', 'POST'])
def reminders():
    if 'user_id' not in session: return jsonify({"error":"Unauthorized"}), 401
    uid = session['user_id']
    if request.method == 'GET':
        rows = database.get_reminders(uid)
        return jsonify([{"id": r["id"], "title": r["title"], "date": r["date"], "time": r["time"], "status": r["status"]} for r in rows])
    elif request.method == 'POST':
        data = request.json
        database.add_reminder(uid, data.get('title'), data.get('date'), data.get('time'))
        return jsonify({"message": "Reminder added"})

@app.route('/api/reminders/<int:reminder_id>', methods=['PUT', 'DELETE'])
def reminder_ops(reminder_id):
    if 'user_id' not in session: return jsonify({"error":"Unauthorized"}), 401
    if request.method == 'PUT':
        database.check_reminder(reminder_id)
        return jsonify({"message": "Checked"})
    elif request.method == 'DELETE':
        database.delete_reminder(reminder_id)
        return jsonify({"message": "Deleted"})

# Lines 121-133: Save contact/support messages submitted from the website contact form.
@app.route('/api/contact', methods=['POST'])
def contact():
    if 'user_id' not in session: return jsonify({"error":"Unauthorized"}), 401
    data = request.json
    name = data.get('name')
    email = data.get('email')
    message = data.get('message')
    
    if not all([name, email, message]):
        return jsonify({"error": "All fields are required"}), 400

    database.add_contact_message(name, email, message)
    return jsonify({"message": "Your message has been sent successfully. We will get back to you soon!"})


# Lines 136-172: Accept counseling or support booking requests and store the chosen provider details.
@app.route('/api/booking', methods=['POST'])
def booking():
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    email = (data.get('email') or '').strip().lower()
    phone = (data.get('phone') or '').strip()
    service_type = (data.get('service_type') or '').strip()
    support_need = (data.get('support_need') or '').strip()
    preferred_mode = (data.get('preferred_mode') or '').strip()
    preferred_time = (data.get('preferred_time') or '').strip()
    notes = (data.get('notes') or '').strip()
    provider_name = (data.get('provider_name') or '').strip()
    provider_role = (data.get('provider_role') or '').strip()
    provider_address = (data.get('provider_address') or '').strip()
    provider_maps_url = (data.get('provider_maps_url') or '').strip()

    if not all([name, email, phone, service_type]):
        return jsonify({"error": "Name, email, phone number, and service type are required"}), 400

    database.add_booking_request(
        name,
        email,
        phone,
        service_type,
        support_need=support_need,
        preferred_mode=preferred_mode,
        preferred_time=preferred_time,
        notes=notes,
        provider_name=provider_name,
        provider_role=provider_role,
        provider_address=provider_address,
        provider_maps_url=provider_maps_url,
    )
    return jsonify({"message": "Booking request received. We will reach out soon."})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5002)
