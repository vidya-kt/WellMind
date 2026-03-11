import json
from models.db import get_db_connection


def count_assessments(user_id, week_start, week_end):
    conn = get_db_connection()
    cursor = conn.cursor()

    # ✅ DEBUG INFO
    cursor.execute("""
        SELECT COUNT(*) as total, 
               MIN(submission_date) as first, 
               MAX(submission_date) as last
        FROM dass_responses WHERE user_id = %s
    """, (user_id,))
    debug = cursor.fetchone()
    print(f"🔍 USER {user_id}: {debug[0]} total assessments ({debug[1]} → {debug[2]})")

    cursor.execute("""
        SELECT COUNT(*) 
        FROM dass_responses dr
        JOIN dass_scores ds ON dr.response_id = ds.response_id
        WHERE dr.user_id = %s AND dr.submission_date BETWEEN %s AND %s
    """, (user_id, week_start, week_end))
    count = cursor.fetchone()[0]
    print(f"🔍 WEEK MATCH: {count} assessments in range")

    cursor.close()
    conn.close()
    return count


def count_chat_days(user_id, week_start, week_end):
    # ✅ FIXED: Use chat_messages (your actual table)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(DISTINCT DATE(created_at)) 
        FROM chat_messages  -- Your actual table name
        WHERE user_id = %s AND role = 'user' 
        AND created_at BETWEEN %s AND %s
    """, (user_id, week_start, week_end))
    count = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    return count


def count_chat_messages(user_id, week_start, week_end):
    """Count total user chat messages"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(*) 
        FROM chat_messages 
        WHERE user_id = %s AND role = 'user' 
        AND created_at BETWEEN %s AND %s
    """, (user_id, week_start, week_end))
    count = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    return count


def get_latest_weekly_assessment(user_id, week_start, week_end):
    """Get latest assessment using your exact table joins"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT 
            ds.depression_score as depressionscore,
            ds.anxiety_score as anxietyscore, 
            ds.stress_score as stressscore,
            ds.severity_level as severitylevel,
            ld.sleep_quality as sleepquality,
            ld.exercise_freq as exercisefreq,
            ld.screen_time as screentime,
            ld.social_engagement as socialengagement,
            ld.age as age,
            p.predicted_condition as predictedcondition,
            p.confidence as confidence
        FROM dass_scores ds
        JOIN dass_responses dr ON ds.response_id = dr.response_id
        LEFT JOIN predictions p ON p.score_id = ds.score_id
        LEFT JOIN lifestyle_data ld ON ld.lifestyle_id = p.lifestyle_id
        WHERE dr.user_id = %s 
        AND dr.submission_date BETWEEN %s AND %s
        ORDER BY dr.submission_date DESC 
        LIMIT 1
    """, (user_id, week_start, week_end))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result or {}


def get_weekly_chat_history(user_id, week_start, week_end):
    """Get raw chat history for Gemini"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT role, message, created_at 
        FROM chat_messages 
        WHERE user_id = %s AND created_at BETWEEN %s AND %s
        ORDER BY created_at ASC
    """, (user_id, week_start, week_end))
    history = cursor.fetchall()
    cursor.close()
    conn.close()
    return history


def generate_gemini_chat_summary(user_id, week_start, week_end):
    """Enhanced Gemini chat analysis with full debugging"""
    chat_history = get_weekly_chat_history(user_id, week_start, week_end)

    if not chat_history:
        print("🔍 No chat history found")
        return None

    active_days = len(set(msg['created_at'].date() for msg in chat_history))
    total_messages = len([msg for msg in chat_history if msg['role'] == 'user'])

    print(f"🔍 Chat stats: {total_messages} user msgs, {active_days} days, {len(chat_history)} total records")

    # Prepare context (last 15 messages max)
    history_lines = []
    for msg in chat_history[-15:]:
        role = "User" if msg['role'] == 'user' else "WellMind AI"
        time_str = msg['created_at'].strftime("%m-%d %H:%M")
        truncated_msg = msg['message'][:100] + "..." if len(msg['message']) > 100 else msg['message']
        history_lines.append(f"{time_str} | {role}: {truncated_msg}")

    # Replace the prompt variable with this ENHANCED version:
    prompt = f"""WEEKLY WELLNESS REPORT – EMOTIONAL SUMMARY

    You are generating a SHORT weekly emotional summary for a wellness tracking report.

    STRICT INSTRUCTIONS:
    - Do NOT provide crisis counseling.
    - Do NOT include helplines, phone numbers, or emergency advice.
    - Do NOT act like a therapist.
    - Keep the tone neutral, supportive, and observational.
    - Write in second person ("you").
    - Maximum 3 sentences, under 40 words.

    WEEKLY CHAT STATS:
    • {total_messages} user messages
    • {active_days} active days

    RECENT CONVERSATIONS:
    {chr(10).join(history_lines)}

    Write a brief summary describing:
    1. Main topics discussed
    2. General emotional tone
    3. A gentle encouraging observation

    ONLY write the summary text.
    """

    print(f"🔍 Sending to Gemini: {len(history_lines)} messages...")

    try:
        from chatbot.gemini_client import create_chat_reply
        summary = create_chat_reply(
            user_message=prompt,
            history=[],
            has_assessment=False,
            context_text=""
        )

        print(f"🔍 Gemini response: {summary[:100]}...")

        # Validate Gemini output
        if len(summary.strip()) < 20:
            raise Exception("Gemini response too short")

        themes = extract_themes(summary)
        print(f"🔍 Generated themes: {themes}")

        return {
            "gemini_summary": summary.strip(),
            "active_days": active_days,
            "total_messages": total_messages,
            "themes_detected": themes
        }


    except Exception as e:
        print(f"🔍 ❌ Gemini failed: {str(e)}")
        # Enhanced fallback
        sample_chats = " | ".join(
            [line.split(" | ")[-1][:50] for line in history_lines[:3]]) if history_lines else "general wellness"
        fallback = f"You had {total_messages} conversations over {active_days} days about {sample_chats}."
        # ✅ FIXED: Safe theme extraction
        fallback_themes = extract_themes(fallback)
        return {
            "gemini_summary": fallback,
            "active_days": active_days,
            "total_messages": total_messages,
            "themes_detected": fallback_themes  # ✅ Fixed
        }


def extract_themes(summary_text):
    """Extract themes from Gemini summary - FIXED"""
    themes = []
    text = summary_text.lower()

    #  FIXED: Use tuples (hashable) instead of lists
    theme_keywords = {
        ("stress", "work", "pressure", "deadline"): "Stress management",
        ("anxiety", "worry", "panic", "nervous"): "Anxiety patterns",
        ("sleep", "tired", "rest", "insomnia"): "Sleep concerns",
        ("happy", "good", "better", "progress"): "Positive progress",
        ("exercise", "walk", "activity"): "Physical wellness",
        ("social", "friend", "family"): "Social connections"
    }

    for keywords, theme in theme_keywords.items():
        if any(keyword in text for keyword in keywords):
            themes.append(theme)

    return ', '.join(themes) if themes else "General wellness discussions"


def get_weekly_report_type(user_id, week_start, week_end):
    """Decision logic for 4 cases"""
    assessments = count_assessments(user_id, week_start, week_end)
    chat_days = count_chat_days(user_id, week_start, week_end)
    chat_messages = count_chat_messages(user_id, week_start, week_end)

    if assessments == 0 and chat_messages == 0:
        return "none"
    if assessments >= 1:
        return "full"
    if chat_days >= 2:
        return "chat_only"
    return "none"


def insert_weekly_report(user_id, week_start, week_end, report_type, report_data):
    """Insert weekly report"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO weekly_reports (user_id, week_start, week_end, report_type, report_data)
        VALUES (%s, %s, %s, %s, %s)
    """, (user_id, week_start, week_end, report_type, json.dumps(report_data)))
    conn.commit()
    report_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return report_id


def get_user_weekly_reports(user_id, limit=10):
    """Get user's report history (excluding deleted ones)"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT report_id, week_start, week_end, report_type, report_data, created_at
        FROM weekly_reports 
        WHERE user_id = %s 
        AND is_deleted = FALSE
        ORDER BY week_start DESC 
        LIMIT %s
    """, (user_id, limit))
    reports = cursor.fetchall()
    cursor.close()
    conn.close()
    return reports


def get_weekly_report_by_id(report_id, user_id):
    """Get specific report by ID (only if not deleted)"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT report_id, week_start, week_end, report_type, report_data, created_at
        FROM weekly_reports 
        WHERE report_id = %s 
        AND user_id = %s
        AND is_deleted = FALSE
    """, (report_id, user_id))
    report = cursor.fetchone()
    cursor.close()
    conn.close()
    return report

def get_all_weekly_assessments(user_id, week_start, week_end):
    """Fetch all assessments in the 7-day weekly window."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT 
            ds.depression_score AS depressionscore,
            ds.anxiety_score AS anxietyscore,
            ds.stress_score AS stressscore,
            ds.severity_level AS severitylevel,
            ld.sleep_quality AS sleepquality,
            ld.exercise_freq AS exercisefreq,
            ld.screen_time AS screentime,
            ld.social_engagement AS socialengagement,
            ld.age AS age,
            p.predicted_condition AS predictedcondition,
            p.confidence AS confidence,
            dr.submission_date AS submission_date
        FROM dass_scores ds
        JOIN dass_responses dr ON ds.response_id = dr.response_id
        LEFT JOIN predictions p ON p.score_id = ds.score_id
        LEFT JOIN lifestyle_data ld ON ld.lifestyle_id = p.lifestyle_id
        WHERE dr.user_id = %s
        AND dr.submission_date BETWEEN %s AND %s
        ORDER BY dr.submission_date ASC
    """, (user_id, week_start, week_end))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

