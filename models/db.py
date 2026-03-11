import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
import os
import logging

load_dotenv()

logger = logging.getLogger("db")
logger.setLevel(logging.DEBUG)

if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(asctime)s] db: %(message)s"))
    logger.addHandler(handler)


def get_db_connection():
    """Safe MySQL connection with UTF-8 support & error logging."""
    try:
        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"),
            charset="utf8mb4",
            collation="utf8mb4_unicode_ci"
        )
        return conn
    except Error as e:
        logger.error(f"Database connection error: {e}")
        return None
