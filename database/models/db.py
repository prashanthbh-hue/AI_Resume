from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
import os
from dotenv import load_dotenv
from urllib.parse import quote_plus
import sys

# Load environment variables from .env file
load_dotenv()

# 1. Retrieve credentials with safety checks
DB_USER = os.getenv("DB_USERNAME")
raw_password = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME")

# 2. Encode password safely
if raw_password is None:
    print("[ERROR] 'DB_PASSWORD' not found in .env file.")
    DB_PASSWORD = ""
else:
    DB_PASSWORD = quote_plus(raw_password)

# 3. Validation Check
if not DB_USER or not DB_NAME:
    print(f"[ERROR] Missing credentials. User: {DB_USER}, DB: {DB_NAME}")

# 4. Construct Connection Strings
DATABASE_URL_NO_DB = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/"
DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# 5. Create Database Automatically
try:
    engine_no_db = create_engine(DATABASE_URL_NO_DB, echo=False)
    with engine_no_db.connect() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}"))
    print(f"[OK] Database '{DB_NAME}' ensured.")
except Exception as e:
    print(f"[ERROR] Error creating/checking database: {e}")

# 6. SQLAlchemy Setup
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def init_db():
    try:
        from database.model_all import Base as ModelBase
        ModelBase.metadata.create_all(bind=engine)
        print("[OK] Tables created successfully!")
    except Exception as e:
        print(f"[ERROR] Table creation failed: {e}")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
