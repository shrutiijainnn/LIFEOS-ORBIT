from datetime import datetime
from flask import Blueprint, g, jsonify, render_template, request
from werkzeug.utils import secure_filename
import os
import uuid

from backend.database.db import get_db
from backend.routes.auth import login_required
from backend.services.modules_registry import LIFEOS_MODULES
from modules.document_intelligence.extractor import SUPPORTED_EXTENSIONS, extract_text_from_file
from modules.document_intelligence.processor import _call_gemini

lia_bp = Blueprint("lia_space", __name__)


@lia_bp.route("/module/lia-space", methods=["GET"])
@login_required
def lia_space_page():
    today_label = datetime.now().strftime("%a, %d %b %Y")
    return render_template(
        "modules/lia_space.html",
        active_page="lia-space",
        modules=LIFEOS_MODULES,
        today_label=today_label,
    )


@lia_bp.route("/api/lia/chats", methods=["GET"])
@login_required
def list_chats():
    q = (request.args.get("q") or "").strip().lower()
    db = get_db()
    rows = db.execute(
        "SELECT id, title, created_at, updated_at FROM lia_chats WHERE user_id = ? ORDER BY updated_at DESC, id DESC",
        (g.user["id"],),
    ).fetchall()
    chats = [dict(r) for r in rows if not q or q in r["title"].lower()]

    docs = db.execute(
        "SELECT id, filename FROM documents WHERE user_id = ? ORDER BY created_at DESC LIMIT 20",
        (g.user["id"],),
    ).fetchall()
    return jsonify({"chats": chats, "documents": [dict(d) for d in docs]}), 200


@lia_bp.route("/api/lia/chats", methods=["POST"])
@login_required
def create_chat():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "New Chat").strip()[:80]
    db = get_db()
    cur = db.execute("INSERT INTO lia_chats (user_id, title) VALUES (?, ?)", (g.user["id"], title))
    db.commit()
    return jsonify({"chat": {"id": cur.lastrowid, "title": title}}), 201


@lia_bp.route("/api/lia/chats/<int:chat_id>/messages", methods=["GET"])
@login_required
def get_messages(chat_id: int):
    db = get_db()
    chat = db.execute("SELECT id, title FROM lia_chats WHERE id = ? AND user_id = ?", (chat_id, g.user["id"])).fetchone()
    if chat is None:
        return jsonify({"error": "Chat not found."}), 404
    msgs = db.execute(
        "SELECT id, sender, content, created_at FROM lia_messages WHERE chat_id = ? AND user_id = ? ORDER BY id ASC",
        (chat_id, g.user["id"]),
    ).fetchall()
    return jsonify({"chat": dict(chat), "messages": [dict(m) for m in msgs]}), 200


@lia_bp.route("/api/lia/chats/<int:chat_id>", methods=["DELETE"])
@login_required
def delete_chat(chat_id: int):
    db = get_db()
    db.execute("DELETE FROM lia_chats WHERE id = ? AND user_id = ?", (chat_id, g.user["id"]))
    db.commit()
    return jsonify({"status": "deleted"}), 200


@lia_bp.route("/api/lia/send", methods=["POST"])
@login_required
def send_message():
    if request.content_type and "multipart/form-data" in request.content_type:
        chat_id = request.form.get("chat_id") or None
        if chat_id:
            chat_id = int(chat_id)
        prompt = (request.form.get("message") or "").strip()
        doc_id = request.form.get("doc_id") or None
        tool_mode = (request.form.get("tool_mode") or "").strip()
        attached_file = request.files.get("attachment")
    else:
        data = request.get_json(silent=True) or {}
        chat_id = data.get("chat_id")
        prompt = (data.get("message") or "").strip()
        doc_id = data.get("doc_id")
        tool_mode = (data.get("tool_mode") or "").strip()
        attached_file = None

    if not prompt and not attached_file:
        return jsonify({"error": "Please enter a message."}), 400
    if not prompt and attached_file:
        prompt = f"Analyze attached file: {attached_file.filename}"

    db = get_db()
    if not chat_id:
        title = prompt[:45] + ("..." if len(prompt) > 45 else "")
        cur = db.execute("INSERT INTO lia_chats (user_id, title) VALUES (?, ?)", (g.user["id"], title))
        chat_id = cur.lastrowid
    else:
        chat = db.execute("SELECT id, title FROM lia_chats WHERE id = ? AND user_id = ?", (chat_id, g.user["id"])).fetchone()
        if chat is None:
            return jsonify({"error": "Chat not found."}), 404
        if chat["title"] == "New Chat":
            db.execute("UPDATE lia_chats SET title = ? WHERE id = ?", (prompt[:45], chat_id))

    attach_ctx = ""
    if attached_file and attached_file.filename:
        safe_name = secure_filename(attached_file.filename)
        ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else "txt"
        from flask import current_app

        tmp_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], str(g.user["id"]), "lia_attachments")
        os.makedirs(tmp_dir, exist_ok=True)
        save_path = os.path.join(tmp_dir, f"{uuid.uuid4().hex}_{safe_name}")
        attached_file.save(save_path)
        if ext in SUPPORTED_EXTENSIONS:
            extracted, _ = extract_text_from_file(save_path, ext)
        else:
            try:
                with open(save_path, "r", encoding="utf-8", errors="replace") as f:
                    extracted = f.read(6000)
            except Exception:
                extracted = ""
        attach_ctx = f"\nAttached File ({safe_name}):\n{extracted[:6000]}\n"

    display_user_msg = prompt if not attached_file else f"{prompt}\n[Attached: {attached_file.filename}]"
    db.execute(
        "INSERT INTO lia_messages (chat_id, user_id, sender, content) VALUES (?, ?, 'user', ?)",
        (chat_id, g.user["id"], display_user_msg),
    )

    goals = db.execute("SELECT title, progress FROM goals WHERE user_id = ? LIMIT 5", (g.user["id"],)).fetchall()
    goals_ctx = ", ".join(f"{r['title']} ({r['progress']}%)" for r in goals) or "None yet"

    doc_ctx = ""
    if doc_id:
        doc = db.execute(
            "SELECT filename, extracted_text FROM documents WHERE id = ? AND user_id = ?",
            (doc_id, g.user["id"]),
        ).fetchone()
        if doc:
            doc_ctx = f"\nSelected Document ({doc['filename']}):\n{(doc['extracted_text'] or '')[:6000]}\n"

    tool_hint = f"Active tool mode: {tool_mode}.\n" if tool_mode else ""
    full_prompt = (
        f"You are LIA (Life Intelligence Agent) inside LIFEOS ORBIT, speaking with {g.user['full_name']}.\n"
        f"User's active goals: {goals_ctx}.\n"
        f"{tool_hint}{doc_ctx}{attach_ctx}"
        f"Help clearly, concisely, and practically. Use clean formatting.\n\n"
        f"User: {prompt}"
    )

    reply, err = _call_gemini(full_prompt)
    if not reply:
        reply = (
            f"I'm LIA, your LIFEOS assistant. (Gemini API note: {err or 'offline mode'})\n\n"
            f"For '{prompt}', you can check your active goals ({goals_ctx}) or open Document Intelligence / Predictive Analysis from the sidebar."
        )

    db.execute(
        "INSERT INTO lia_messages (chat_id, user_id, sender, content) VALUES (?, ?, 'lia', ?)",
        (chat_id, g.user["id"], reply),
    )
    db.execute("UPDATE lia_chats SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (chat_id,))
    db.execute(
        "INSERT INTO activity_logs (user_id, module_slug, action, summary) VALUES (?, 'lia-space', 'chat', ?)",
        (g.user["id"], f"Chatted with LIA: {prompt[:40]}"),
    )
    db.commit()

    return jsonify({"chat_id": chat_id, "reply": reply, "user_message": display_user_msg}), 200
