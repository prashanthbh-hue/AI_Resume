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
    
    # Check if id_currency is NOT NULL
    cur.execute("DESCRIBE job_description;")
    columns = cur.fetchall()
    
    print("Checking job_description schema...")
    for col in columns:
        if col[0] == 'id_currency':
            print(f"id_currency info: {col}")
            if col[2] == 'YES':
                print("✓ id_currency is already nullable")
            else:
                print("⚠ id_currency is NOT NULL, trying to make it nullable...")
                try:
                    cur.execute("ALTER TABLE job_description MODIFY COLUMN id_currency INT NULL;")
                    con.commit()
                    print("✓ id_currency is now nullable")
                except Exception as e:
                    print(f"❌ Could not modify column: {e}")
    
    con.close()
except Exception as e:
    print(f"❌ Error: {e}")
