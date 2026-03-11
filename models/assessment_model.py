from models.db import get_db_connection
import json

# -----------------------------
# 1️⃣ Insert DASS responses (q1–q21)
# -----------------------------
def insert_dass_responses(user_id, responses):
    """
    Insert user's DASS-21 answers.
    :param user_id: ID of the logged-in user
    :param responses: list of 21 integer responses [0–3]
    :return: response_id
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    query = """
        INSERT INTO dass_responses
        (user_id, q1,q2,q3,q4,q5,q6,q7,q8,q9,q10,q11,q12,q13,q14,q15,q16,q17,q18,q19,q20,q21)
        VALUES (%s, %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    cursor.execute(query, [user_id] + responses)
    conn.commit()
    response_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return response_id


# -----------------------------
# 2️⃣ Insert DASS scores
# -----------------------------
def insert_dass_scores(response_id, depression, anxiety, stress, overall):
    conn = get_db_connection()
    cursor = conn.cursor()
    query = """
        INSERT INTO dass_scores
        (response_id, depression_score, anxiety_score, stress_score, severity_level)
        VALUES (%s, %s, %s, %s, %s)
    """
    cursor.execute(query, (response_id, depression, anxiety, stress, overall))
    conn.commit()
    score_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return score_id


# -----------------------------
# 3️⃣ Insert lifestyle data
# -----------------------------
def insert_lifestyle_data(user_id, sleep, exercise, screen_time, social, age):
    conn = get_db_connection()
    cursor = conn.cursor()
    query = """
        INSERT INTO lifestyle_data
        (user_id, sleep_quality, exercise_freq, screen_time, social_engagement, age)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    cursor.execute(query, (user_id, sleep, exercise, screen_time, social, age))
    conn.commit()
    lifestyle_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return lifestyle_id


# -----------------------------
# 4️⃣ Insert prediction result
# -----------------------------
def insert_prediction(user_id, score_id, lifestyle_id, predicted_label, confidence, top_features, model_name="lgbm_combined"):
    conn = get_db_connection()
    cursor = conn.cursor()
    query = """
        INSERT INTO predictions
        (user_id, score_id, lifestyle_id, predicted_condition, confidence, shap_top_features, model_used)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    shap_json = json.dumps(top_features) if top_features else None
    cursor.execute(query, (
        user_id, score_id, lifestyle_id, predicted_label, confidence, shap_json, model_name
    ))
    conn.commit()
    prediction_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return prediction_id


# -----------------------------
# 5️⃣ Insert progress tracking
# -----------------------------
def insert_progress(user_id, depression, anxiety, stress, predicted_label, improvement):
    conn = get_db_connection()
    cursor = conn.cursor()
    query = """
        INSERT INTO progress_tracking
        (user_id, depression_score, anxiety_score, stress_score, predicted_condition, improvement_status)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    cursor.execute(query, (user_id, depression, anxiety, stress, predicted_label, improvement))
    conn.commit()
    progress_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return progress_id


# -----------------------------
# 6️⃣ Fetch previous progress to compare improvement
# -----------------------------
def get_latest_progress(user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT depression_score, anxiety_score, stress_score
        FROM progress_tracking
        WHERE user_id = %s
        ORDER BY date DESC
        LIMIT 1
    """, (user_id,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result
