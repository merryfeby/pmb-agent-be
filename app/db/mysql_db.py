import mysql.connector
from app.core.config import DB_HOST, DB_USER, DB_PASSWORD, DB_NAME

def get_db_connection():
  try:
    conn = mysql.connector.connect(
      host=DB_HOST,
      user=DB_USER,
      password=DB_PASSWORD,
      database=DB_NAME
    )
    return conn
  except Exception as e:
    print(f"Error koneksi ke MySQL: {e}")
    return None