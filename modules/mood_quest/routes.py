from collections import Counter
from datetime import datetime
from flask import Blueprint, g, jsonify, render_template, request

from backend.database.db import get_db
from backend.routes.auth import login_required
from backend.services.modules_registry import LIFEOS_MODULES
from modules.document_intelligence.processor import _call_gemini

mood_bp = Blueprint("mood_quest", __name__)

MOOD_SUGGESTIONS = {
    "Happy": {
        "message": "Love that positive energy! Channel it into a fun brain challenge or creative flow.",
        "games": ["Word Quest", "Color Connect", "Number Puzzle"],
    },
    "Calm": {
        "message": "You're in a balanced headspace. Enjoy a mindful puzzle or gentle focus.",
        "games": ["Zen Garden", "Memory Match", "Color Connect"],
    },
    "Tired": {
        "message": "Take a short 3-minute mental reset before pushing further.",
        "games": ["Breathe & Glow", "Zen Garden", "Memory Match"],
    },
    "Sad": {
        "message": "Be gentle with yourself today. A soothing reset or quick uplifting game can help.",
        "games": ["Breathe & Glow", "Zen Garden", "Color Connect"],
    },
    "Stressed": {
        "message": "Let's slow things down for a few minutes and release that tension.",
        "games": ["Breathe & Glow", "Zen Garden", "Memory Match"],
    },
    "Anxious": {
        "message": "Ground yourself with paced breathing and a calm visual activity.",
        "games": ["Breathe & Glow", "Zen Garden", "Number Puzzle"],
    },
    "Neutral": {
        "message": "Pick a quick energizer or a relaxing break depending on what you need next.",
        "games": ["Memory Match", "Word Quest", "Breathe & Glow"],
    },
}


@mood_bp.route("/module/mood-quest", methods=["GET"])
@login_required
def mood_quest_page():
    today_label = datetime.now().strftime("%a, %d %b %Y")
    return render_template(
        "modules/mood_quest.html",
        active_page="mood-quest",
        modules=LIFEOS_MODULES,
        today_label=today_label,
    )


@mood_bp.route("/api/mood/overview", methods=["GET"])
@login_required
def mood_overview():
    db = get_db()
    rows = db.execute(
        """
        SELECT id, mood, custom_note, suggested_activity, created_at
        FROM mood_logs
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 20
        """,
        (g.user["id"],),
    ).fetchall()
    logs = [dict(r) for r in rows]
    counts = Counter(l["mood"] for l in logs)
    latest_mood = logs[0]["mood"] if logs else "Not checked in"

    return jsonify(
        {
            "latest_mood": latest_mood,
            "counts": dict(counts),
            "logs": logs[:7],
        }
    ), 200


@mood_bp.route("/api/mood/checkin", methods=["POST"])
@login_required
def mood_checkin():
    data = request.get_json(silent=True) or {}
    mood = (data.get("mood") or "").strip()
    custom_note = (data.get("custom_note") or "").strip()

    if not mood and not custom_note:
        return jsonify({"error": "Please select a mood or describe how you feel."}), 400

    if not mood and custom_note:
        lower = custom_note.lower()
        if any(w in lower for w in ("tired", "exhausted", "sleepy", "drained")):
            mood = "Tired"
        elif any(w in lower for w in ("stress", "overwhelm", "pressure", "deadline")):
            mood = "Stressed"
        elif any(w in lower for w in ("anxious", "worried", "nervous")):
            mood = "Anxious"
        elif any(w in lower for w in ("sad", "low", "down", "upset")):
            mood = "Sad"
        elif any(w in lower for w in ("happy", "great", "excited", "good")):
            mood = "Happy"
        elif any(w in lower for w in ("calm", "peace", "relaxed")):
            mood = "Calm"
        else:
            mood = "Neutral"

    preset = MOOD_SUGGESTIONS.get(mood, MOOD_SUGGESTIONS["Neutral"])
    ai_message = preset["message"]
    if custom_note:
        ai_out, _ = _call_gemini(
            f"The user feels '{mood}' and wrote: '{custom_note}'. "
            f"Give 1 warm, supportive, non-medical 2-sentence suggestion for a short 3-5 minute mental refresh activity (game, puzzle, or breathing)."
        )
        if ai_out:
            ai_message = ai_out

    db = get_db()
    db.execute(
        "INSERT INTO mood_logs (user_id, mood, custom_note, suggested_activity) VALUES (?, ?, ?, ?)",
        (g.user["id"], mood, custom_note, ", ".join(preset["games"])),
    )
    db.execute(
        "INSERT INTO activity_logs (user_id, module_slug, action, summary) VALUES (?, 'mood-quest', 'checkin', ?)",
        (g.user["id"], f"Mood check-in: {mood}"),
    )
    db.commit()

    return jsonify(
        {
            "mood": mood,
            "message": ai_message,
            "recommended_games": preset["games"],
        }
    ), 201
