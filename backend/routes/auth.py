from functools import wraps
from flask import Blueprint, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from backend.database.db import get_db

auth_bp = Blueprint("auth", __name__)


def load_logged_in_user():
    """Load the authenticated user from the server-side session."""
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
        g.prefs = {"theme": "light", "sidebar_state": "open"}
        return

    db = get_db()
    user = db.execute(
        "SELECT id, full_name, email, role_label, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if user is None:
        session.clear()
        g.user = None
        g.prefs = {"theme": "light", "sidebar_state": "open"}
        return

    prefs = db.execute(
        "SELECT theme, sidebar_state FROM user_preferences WHERE user_id = ?",
        (user_id,),
    ).fetchone()

    g.user = dict(user)
    g.prefs = (
        dict(prefs)
        if prefs is not None
        else {"theme": "light", "sidebar_state": "open"}
    )


def login_required(view):
    """Protect page routes and API endpoints using server-side session identity."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required."}), 401
            return redirect(url_for("auth.login_page"))
        return view(*args, **kwargs)

    return wrapped_view


@auth_bp.route("/login", methods=["GET"])
def login_page():
    if g.user is not None:
        return redirect(url_for("core.home"))
    return render_template("auth.html", mode="login")


@auth_bp.route("/register", methods=["GET"])
def register_page():
    if g.user is not None:
        return redirect(url_for("core.home"))
    return render_template("auth.html", mode="register")


@auth_bp.route("/api/auth/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if len(full_name) < 2:
        return jsonify({"error": "Please enter your full name (at least 2 characters)."}), 400
    if "@" not in email or "." not in email:
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long."}), 400

    db = get_db()
    existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing is not None:
        return jsonify({"error": "An account with this email already exists."}), 409

    pw_hash = generate_password_hash(password)
    cursor = db.execute(
        "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
        (full_name, email, pw_hash),
    )
    user_id = cursor.lastrowid
    db.execute(
        "INSERT INTO user_preferences (user_id, theme, sidebar_state) VALUES (?, 'light', 'open')",
        (user_id,),
    )
    db.execute(
        "INSERT INTO notifications (user_id, title, message, module_slug) VALUES (?, ?, ?, ?)",
        (
            user_id,
            "Welcome to LIFEOS ORBIT",
            "Your personal intelligence workspace is ready. Explore modules from the Home screen or sidebar.",
            "home",
        ),
    )
    db.execute(
        "INSERT INTO activity_logs (user_id, module_slug, action, summary) VALUES (?, 'home', 'account_created', 'Joined LIFEOS ORBIT')",
        (user_id,),
    )
    db.commit()

    session.clear()
    session["user_id"] = user_id

    return jsonify({"message": "Account created successfully.", "redirect": url_for("core.home")}), 201


@auth_bp.route("/api/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    db = get_db()
    user = db.execute(
        "SELECT id, full_name, email, password_hash FROM users WHERE email = ?",
        (email,),
    ).fetchone()

    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password."}), 401

    session.clear()
    session["user_id"] = user["id"]

    return jsonify({"message": "Signed in successfully.", "redirect": url_for("core.home")}), 200


@auth_bp.route("/api/auth/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"message": "Signed out.", "redirect": url_for("auth.login_page")}), 200


@auth_bp.route("/api/auth/me", methods=["GET"])
@login_required
def api_me():
    return jsonify({"user": g.user, "preferences": g.prefs}), 200


@auth_bp.route("/api/auth/change-password", methods=["POST"])
@login_required
def api_change_password():
    data = request.get_json(silent=True) or {}
    current_pw = data.get("current_password") or ""
    new_pw = data.get("new_password") or ""

    if len(new_pw) < 6:
        return jsonify({"error": "New password must be at least 6 characters long."}), 400

    db = get_db()
    row = db.execute("SELECT password_hash FROM users WHERE id = ?", (g.user["id"],)).fetchone()
    if row is None or not check_password_hash(row["password_hash"], current_pw):
        return jsonify({"error": "Current password is incorrect."}), 401

    db.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (generate_password_hash(new_pw), g.user["id"]),
    )
    db.commit()
    return jsonify({"message": "Password updated successfully."}), 200
