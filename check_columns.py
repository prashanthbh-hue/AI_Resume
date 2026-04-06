import pymysql
import os
from dotenv import load_dotenv

load_dotenv()

DB_USER = os.getenv("DB_USERNAME", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_NAME = os.getenv("DB_NAME", "resume")
DB_PORT = int(os.getenv("DB_PORT", "3306"))

try:
    con = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT,
        database=DB_NAME
    )
    cur = con.cursor()
    tables = ['m_industry', 'm_office_type', 'm_currency']
    for table in tables:
        print(f"--- {table} ---")
        cur.execute(f"DESCRIBE {table};")
        for row in cur.fetchall():
            print(f" - {row[0]} ({row[1]})")
    con.close()
except Exception as e:
    print(f"Error: {e}")
