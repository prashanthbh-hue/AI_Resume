import pymysql
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

DB_USER = os.getenv("DB_USERNAME", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_NAME = os.getenv("DB_NAME", "resume")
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
    
    # Check current columns in m_timezone
    cur.execute("DESCRIBE m_timezone;")
    columns = cur.fetchall()
    existing_columns = [row[0] for row in columns]
    print(f"\nExisting columns in m_timezone: {existing_columns}")

    # Step 1: Remove the typo column if both exist
    if "timezone_code" in existing_columns and "tmezone_code" in existing_columns:
        print("\n⚠ Found both 'timezone_code' and 'tmezone_code' columns")
        print("Removing the typo column 'tmezone_code'...")
        cur.execute("ALTER TABLE m_timezone DROP COLUMN tmezone_code;")
        con.commit()
        print("✓ Typo column removed.")
    
    # Step 2: Ensure timezone_code exists
    cur.execute("DESCRIBE m_timezone;")
    existing_columns = [row[0] for row in cur.fetchall()]
    
    if "timezone_code" not in existing_columns:
        print("\nAdding correct column 'timezone_code'...")
        cur.execute("ALTER TABLE m_timezone ADD COLUMN timezone_code VARCHAR(10) AFTER timezone_name;")
        con.commit()
        print("✓ Column 'timezone_code' added successfully.")
    else:
        print("\n✓ Column 'timezone_code' exists and is correct.")

    # Show final schema
    cur.execute("DESCRIBE m_timezone;")
    print("\n--- Final m_timezone schema ---")
    for row in cur.fetchall():
        print(f" - {row[0]} ({row[1]})")
    
    print("\n✅ Schema migration complete!")
    con.close()
except Exception as e:
    print(f"❌ Error: {e}")
