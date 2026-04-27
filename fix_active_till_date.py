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
    
    # Check current columns in job_description
    cur.execute("DESCRIBE job_description;")
    columns = cur.fetchall()
    existing_columns = [row[0] for row in columns]
    print(f"\nExisting columns in job_description: {existing_columns}")

    # Add missing active_till_date column if it doesn't exist
    if "active_till_date" not in existing_columns:
        print("\nAdding column 'active_till_date' to job_description...")
        cur.execute("ALTER TABLE job_description ADD COLUMN active_till_date DATETIME AFTER expiry_date;")
        con.commit()
        print("✓ Column 'active_till_date' added successfully.")
    else:
        print("\n✓ Column 'active_till_date' already exists.")

    # Show final schema
    cur.execute("DESCRIBE job_description;")
    print("\n--- Final job_description schema (relevant columns) ---")
    for row in cur.fetchall():
        if 'date' in row[0].lower() or row[0] in ['expiry_date', 'active_till_date']:
            print(f" - {row[0]} ({row[1]})")
    
    print("\n✅ Schema migration complete!")
    con.close()
except Exception as e:
    print(f"❌ Error: {e}")
