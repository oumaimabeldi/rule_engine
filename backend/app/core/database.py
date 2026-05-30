from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import os

# Database URL from environment variable (Docker Compose)
import time

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db:5432/rule_engine")

def get_engine():
    retries = 5
    while retries > 0:
        try:
            engine = create_engine(DATABASE_URL)
            # Try to connect
            with engine.connect() as conn:
                pass
            print("Database connected successfully!")
            return engine
        except Exception as e:
            print(f"Database connection failed, retrying in 5s... ({e})")
            retries -= 1
            time.sleep(5)
    raise Exception("Could not connect to database")

engine = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
