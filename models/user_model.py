from models.db import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash


def register_user(name, email, password, preferred_name=None):
    conn = get_db_connection()
    cursor = conn.cursor()

    hashed_password = generate_password_hash(password)

    query = """
        INSERT INTO users (name, preferred_name, email, password_hash)
        VALUES (%s, %s, %s, %s)
    """

    cursor.execute(query, (name, preferred_name, email, hashed_password))
    conn.commit()
    cursor.close()
    conn.close()



def login_user(email, password):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    query = "SELECT * FROM users WHERE email=%s"
    cursor.execute(query, (email,))
    user = cursor.fetchone()

    cursor.close()
    conn.close()

    if user and check_password_hash(user['password_hash'], password):
        return user
    return None

def get_user_by_email(email):
    """Fetch user by email"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
    user = cursor.fetchone()
    conn.close()
    return user


def update_user_password(email, new_password):
    """Update user password (hashed for security)"""
    conn = get_db_connection()
    cursor = conn.cursor()
    hashed_pw = generate_password_hash(new_password)
    cursor.execute("UPDATE users SET password_hash = %s WHERE email = %s", (hashed_pw, email))

    conn.commit()
    conn.close()

def update_user_profile(user_id, full_name, preferred_name):
    """Update basic profile settings"""
    conn = get_db_connection()
    cursor = conn.cursor()

    query = """
        UPDATE users 
        SET name = %s, preferred_name = %s
        WHERE user_id = %s
    """
    cursor.execute(query, (full_name, preferred_name, user_id))
    conn.commit()

    cursor.close()
    conn.close()
