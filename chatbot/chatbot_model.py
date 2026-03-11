from models.db import get_db_connection
from datetime import datetime
import logging

logger = logging.getLogger("chatbot_model")
logger.setLevel(logging.DEBUG)

if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(asctime)s] chatbot_model: %(message)s"))
    logger.addHandler(handler)


def log_message(user_id, role, message):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO chat_messages (user_id, role, message, created_at)
        VALUES (%s, %s, %s, NOW())
    """, (user_id, role, message[:500]))
    conn.commit()
    cursor.close()
    conn.close()
