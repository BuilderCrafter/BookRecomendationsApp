from __future__ import annotations
from dataclasses import dataclass
from typing import Dict
import pandas as pd
from sqlalchemy.orm import Session
from database.models import Book, Rating # noqa

MIN_COMMON_DEFAULT = 10

@dataclass
class Artifact:
    """
    Post-processed cache we keep in memory. Added maps for responses
     - merged ratings+books with a precomputed lowercased title for fast filtering
     - Title map with proper casing used for responses
     - Author map with proper casing used for responses
    """
    df: pd.DataFrame                       # columns: user_id, book_id, rating, title, title_lower
    title_map: Dict[int, str]              # book_id -> original title (proper casing)
    author_map: Dict[int, str | None]      # book_id -> author or None

def build_artifact(db: Session) -> Artifact:
    """
    Load only the essentials from Postgres and build a compact DataFrame for the recommender module.
    """
    # Pull the data from the db
    books = db.query(Book.book_id, Book.title, Book.author).all()
    ratings = db.query(Rating.user_id, Rating.book_id, Rating.rating).all()

    # Pandas frames
    bdf = pd.DataFrame(books, columns=["book_id", "title", "author"])
    rdf = pd.DataFrame(ratings, columns=["user_id", "book_id", "rating"])

    # Build an empty artifact
    if bdf.empty or rdf.empty:
        empty = pd.DataFrame(columns=["user_id", "book_id", "rating", "title", "title_lower"])
        return Artifact(df=empty, title_map={}, author_map={})

    # Merge ratings with book titles (keep original title casing for output)
    df = rdf.merge(bdf, on="book_id", how="inner")

    # Lowercased title for matching like the original script
    df["title_lower"] = df["title"].astype("string").str.strip().str.lower()

    # Keep only what we need for the engine
    df = df[["user_id", "book_id", "rating", "title", "title_lower"]].copy()

    title_map = {int(r.book_id): r.title for r in books}
    author_map = {int(r.book_id): r.author for r in books}

    return Artifact(df=df, title_map=title_map, author_map=author_map)