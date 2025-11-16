from typing import Generator
from database.db import SessionLocal # noqa

def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
