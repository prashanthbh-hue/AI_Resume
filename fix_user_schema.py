import pymysql
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

DB_USER = os.getenv("DB_USERNAME", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "12345")
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_NAME = os.getenv("DB_NAME", "ats")
DB_PORT = int(os.getenv("DB_PORT", "3306"))

print(f"Connecting to {DB_NAME} at {DB_HOST}:{DB_PORT} as {DB_USER}...")

try:
    con = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT,
        database=DB_NAME
    )
    cur = con.cursor()
    
    # Check current columns in m_user
    cur.execute("DESCRIBE m_user;")
    existing_columns = [row[0] for row in cur.fetchall()]
    print(f"Existing columns in m_user: {existing_columns}")

    # Add missing columns if they don't exist
    if "is_logged_in" not in existing_columns:
        print("Adding column 'is_logged_in' to m_user...")
        cur.execute("ALTER TABLE m_user ADD COLUMN is_logged_in TINYINT DEFAULT 0 AFTER is_active;")
        con.commit()
        print("Column 'is_logged_in' added successfully.")
    else:
        print("Column 'is_logged_in' already exists.")

    if "is_active" not in existing_columns:
        print("Adding column 'is_active' to m_user...")
        cur.execute("ALTER TABLE m_user ADD COLUMN is_active TINYINT DEFAULT 1 AFTER id_role;")
        con.commit()
        print("Column 'is_active' added successfully.")

    if "status_flag" not in existing_columns:
        print("Adding column 'status_flag' to m_user...")
        cur.execute("ALTER TABLE m_user ADD COLUMN status_flag TINYINT DEFAULT 1;")
        con.commit()
        print("Column 'status_flag' added successfully.")

    con.close()
    print("Schema fix complete.")

except Exception as e:
    print(f"Error fixing schema: {e}")
