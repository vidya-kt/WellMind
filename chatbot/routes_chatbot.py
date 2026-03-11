# chatbot/routes_chatbot.py
from flask import request, jsonify, session
from models.db import get_db_connection
from chatbot.gemini_client import create_chat_reply, build_context_text, create_safe_followup_reply
from chatbot.safety import is_crisis_message, SAFETY_RESPONSE, CRISIS_WINDOW
from chatbot.chatbot_model import log_message


CLOSING_PHRASES = {"thank you", "thanks", "thanks!", "thank you!", "ty", "that helps", "appreciate it"}

HELPLINE_QUERIES = [
    "trusted", "real", "working", "legitimate", "verify",
    "authentic", "official", "valid", "reliable",
    "number", "numbers", "call",
    "government", "govt", "approved",
    "safe to call", "can i trust", "is it safe",
    "these numbers work", "helpline numbers",
    "pakka", "confirm", "sure", "thik hai"
]


def is_simple_thanks(msg: str) -> bool:
    return msg.lower().strip() in CLOSING_PHRASES


def _get_latest_assessment(user_id):
    """Fetch latest DASS scores for user."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        """
        SELECT 
            ds.depression_score, 
            ds.anxiety_score, 
            ds.stress_score, 
            ds.severity_level
        FROM dass_scores AS ds
        JOIN dass_responses AS dr 
            ON ds.response_id = dr.response_id
        WHERE dr.user_id = %s
        ORDER BY ds.score_id DESC
        LIMIT 1
        """,
        (user_id,)
    )
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row

def _get_latest_lifestyle(user_id):
    """Fetch latest lifestyle data for user."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        """
        SELECT sleep_quality, exercise_freq, screen_time, social_engagement, age
        FROM lifestyle_data
        WHERE user_id = %s
        ORDER BY lifestyle_id DESC
        LIMIT 1
        """,
        (user_id,)
    )
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row

def _get_latest_prediction(user_id):
    """Fetch latest prediction for user."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        """
        SELECT predicted_condition, confidence
        FROM predictions
        WHERE user_id = %s
        ORDER BY prediction_id DESC  -- assuming prediction_id is PK
        LIMIT 1
        """,
        (user_id,)
    )
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row

def chatbot_api():
    data = request.get_json(silent=True) or {}
    user_message = (data.get("message") or "").strip()
    history = data.get("history", [])

    if not user_message:
        return jsonify({"error": "message is required"}), 400

    # Get authenticated user_id
    user_id = session.get("user_id")

    # ---------- Log user message BEFORE crisis checks ----------
    if user_id:
        log_message(user_id, "user", user_message)

    # ---------- crisis handling ----------
    crisis_remaining = session.get("crisis_remaining", 0)

    if is_crisis_message(user_message):
        session["crisis_remaining"] = CRISIS_WINDOW
        reply_text = SAFETY_RESPONSE

        if user_id:
            log_message(user_id, 'bot', reply_text[:500])

        return jsonify({"reply": reply_text}), 200

    if crisis_remaining > 0:
        session["crisis_remaining"] = crisis_remaining - 1
        reply_text = create_safe_followup_reply(user_message)

        if user_id:
            log_message(user_id, "bot", reply_text)

        return jsonify({"reply": reply_text}), 200

    # ---------- simple thanks, helpline queries ----------
    if is_simple_thanks(user_message):
        reply_text = (
            "You're very welcome. If you want to talk again or explore more strategies, "
            "just send me another message."
        )

        if user_id:
            log_message(user_id, "bot", reply_text)

        return jsonify({"reply": reply_text}), 200

    if any(word in user_message.lower() for word in HELPLINE_QUERIES):
        reply_text = (
            "Absolutely, these are all trusted, government-backed helplines that are actively "
            "helping people 24/7..."
        )

        if user_id:
            log_message(user_id, "bot", reply_text)

        return jsonify({"reply": reply_text}), 200

    # ---------- normal path ----------
    display_name = None
    if user_id:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT name, preferred_name FROM users WHERE user_id=%s", (user_id,))
        u = cursor.fetchone()
        cursor.close()
        conn.close()
        if u:
            display_name = u["preferred_name"] or u["name"]

    assessment = _get_latest_assessment(user_id) if user_id else None
    lifestyle = _get_latest_lifestyle(user_id) if user_id else None
    prediction = _get_latest_prediction(user_id) if user_id else None
    has_assessment = assessment is not None

    context_text = build_context_text(assessment, lifestyle, prediction)
    

    if display_name:
        context_text = f"USER_NAME: {display_name} | " + context_text

    try:
        reply_text = create_chat_reply(
            user_message=user_message,
            history=history,
            has_assessment=has_assessment,
            context_text=context_text,
        )

        # ---------- Log bot reply ----------
        if user_id:
            log_message(user_id, "bot", reply_text)

        return jsonify({"reply": reply_text}), 200

    except Exception as e:
        return jsonify({"error": "Chatbot error", "details": str(e)}), 500
