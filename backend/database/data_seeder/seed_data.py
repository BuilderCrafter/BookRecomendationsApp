from __future__ import annotations
import os, io, sys, argparse, datetime as dt, pandas as pd
from urllib.parse import urlparse
from sqlalchemy import text
from sqlalchemy.engine import Connection
from database.db import engine # noqa

# Your dataset specifics
DEFAULT_SEP = ";"
DEFAULT_ENCODING = "cp1251"  # <- your files use cp1251

def normalize_text_series(s: pd.Series) -> pd.Series:
    s = s.astype("string")             # Unicode-aware
    s = s.str.strip().str.lower()
    s = s.str.replace(r"\s+", " ", regex=True)
    return s

def is_probably_url(u) -> bool:
    # Handle pandas NA/NaN/None cleanly
    if pd.isna(u):
        return False
    if not isinstance(u, str):
        u = str(u)
    u = u.strip()
    if not u:
        return False
    # safe to call lower() now
    if not u.lower().startswith(("http://", "https://")):
        return False
    try:
        p = urlparse(u)
        return bool(p.scheme) and bool(p.netloc)
    except Exception:
        return False

def load_books_df(path: str, sep: str, encoding: str) -> pd.DataFrame:
    df = pd.read_csv(path, sep=sep, encoding=encoding, dtype="string",
                     on_bad_lines="skip", low_memory=False)
    colmap = {
        "ISBN": "isbn",
        "Book-Title": "title",
        "Book-Author": "author",
        "Year-Of-Publication": "pub_year",
        "Publisher": "publisher",
        "Image-URL-S": "original_img_s",
        "Image-URL-M": "original_img_m",
        "Image-URL-L": "original_img_l",
    }
    df = df.rename(columns={k: v for k, v in colmap.items() if k in df.columns})

    df["title"] = df["title"].astype("string")
    df["author"] = df["author"].astype("string")
    df["pub_year"] = pd.to_numeric(df["pub_year"], errors="coerce").fillna(0).astype("Int64")

    # URL hygiene: keep only http/https; else set to NA
    for c in ("original_img_s", "original_img_m", "original_img_l"):
        if c not in df.columns:
            df[c] = pd.Series([pd.NA]*len(df), dtype="string")
        else:
            df[c] = df[c].astype("string").map(lambda x: x if is_probably_url(x) else pd.NA)

    # Ensure ISBN exists
    df["isbn"] = df["isbn"].astype("string").str.strip()
    df = df[df["isbn"].notna() & (df["isbn"] != "")]

    # Deduplicate ISBN
    has_isbn = df["isbn"].notna() & (df["isbn"].str.len() > 0)
    df = df[has_isbn].drop_duplicates(subset=["isbn"], keep="first")

    cols = [
        "isbn", "title", "author",
        "pub_year", "publisher",
        "original_img_s", "original_img_m", "original_img_l",
    ]
    return df[cols]

def copy_dataframe(conn: Connection, df: pd.DataFrame, table: str, columns: list[str]):
    """
    COPY FROM STDIN using psycopg 3 copy protocol.
    """
    import io
    df2 = df.loc[:, columns] # Drop the image URL columns
    buf = io.StringIO()
    # write CSV (no header), empty fields -> '' (we map '' to NULL in COPY)
    df2.to_csv(buf, index=False, header=False, sep=",", na_rep="")
    csv_bytes = buf.getvalue().encode("utf-8")

    raw = conn.connection  # psycopg.Connection (v3)
    collist = ", ".join([f'"{c}"' for c in columns])
    sql = f"COPY {table} ({collist}) FROM STDIN WITH (FORMAT CSV, DELIMITER ',', NULL '')"

    # psycopg3: use cursor.copy(...) context manager and write bytes
    with raw.cursor() as cur:
        with cur.copy(sql) as cp:
            cp.write(csv_bytes)


def load_ratings_staging_and_upsert(conn: Connection, ratings_path: str, sep: str, encoding: str):

    # Read CSV
    df = pd.read_csv(ratings_path,sep=sep,encoding=encoding,dtype="string",on_bad_lines="skip",low_memory=False)

    # Normalize columns
    df = df.rename(columns={
        "User-ID": "user_id",
        "ISBN": "isbn",
        "Book-Rating": "rating",
    })

    # Coerce types
    df["user_id"] = pd.to_numeric(df["user_id"], errors="coerce").astype("Int64")
    df["rating"]  = pd.to_numeric(df["rating"], errors="coerce").astype("Int64")

    total_in = len(df)

    # Keep only valid user_id and rating 1..10 (drops zeros and junk)
    df = df[df["user_id"].notna() & df["rating"].notna()].copy()
    df = df[(df["rating"] >= 1) & (df["rating"] <= 10)]

    # Build isbn -> book_id map from DB (only rows with nonempty ISBN)
    isbn_map_df = pd.read_sql(
        text("SELECT isbn, book_id FROM books WHERE isbn IS NOT NULL AND isbn <> ''"),
        conn
    )

    # Use string dtype to match df types
    isbn_map_df["isbn"] = isbn_map_df["isbn"].astype("string")

    # Map to book_id (left join in pandas)
    df = df.merge(isbn_map_df, on="isbn", how="left")

    # Keep only rows that resolved to a book_id
    df = df[df["book_id"].notna()].copy()

    # Shape final payload: ONLY user_id, book_id, rating
    out = pd.DataFrame({
        "user_id": df["user_id"].astype("Int64"),
        "book_id": df["book_id"].astype("Int64"),
        "rating": df["rating"].astype("Int64"),
    })

    # COPY into a small temp table with the FINAL columns
    conn.execute(text("""
        CREATE TEMP TABLE IF NOT EXISTS tmp_ratings_final(
            user_id BIGINT,
            book_id BIGINT,
            rating  SMALLINT
        ) ON COMMIT DROP;
    """))

    copy_dataframe(conn, out, "tmp_ratings_final", ["user_id", "book_id", "rating"])

    # Upsert into ratings
    conn.execute(text("""
        INSERT INTO ratings(user_id, book_id, rating)
        SELECT user_id, book_id, rating FROM tmp_ratings_final
        ON CONFLICT (user_id, book_id)
        DO UPDATE SET rating = EXCLUDED.rating;
    """))

    return total_in, len(out)

def main():
    ap = argparse.ArgumentParser(description="Bulk seed books and ratings (cp1251, ';').")
    ap.add_argument("--books", required=True)
    ap.add_argument("--ratings", required=True)
    ap.add_argument("--sep", default=DEFAULT_SEP)
    ap.add_argument("--encoding", default=DEFAULT_ENCODING)
    args = ap.parse_args()

    # Books
    with engine.begin() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM books")).scalar()
    if count and count >0:
        print("[books] table already has data; skipping seeding")
    else:
        print(f"[books] {args.books} (sep='{args.sep}', enc='{args.encoding}')")
        books_df = load_books_df(args.books, args.sep, args.encoding)
        print(f"[books] rows after clean/dedupe: {len(books_df):,}")
        with engine.begin() as conn:
            count = conn.execute(text("SELECT COUNT(*) FROM books")).scalar()
            if count and count >0:
                print("[books] table already has data; skipping seeding")
            copy_dataframe(conn, books_df, "books", [
                "isbn", "title", "author",
                "pub_year", "publisher",
            ])
        print("[books] COPY complete.")

    # Ratings
    with engine.begin() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM ratings")).scalar()
    if count and count > 0:
        print("[ratings] table already has data; skipping seeding")
    else:
        print(f"[ratings] {args.ratings} (sep='{args.sep}', enc='{args.encoding}')")
        with engine.begin() as conn:
            total_in, total_valid = load_ratings_staging_and_upsert(conn, args.ratings, args.sep, args.encoding)
        print(f"[ratings] read: {total_in:,} | valid (1..10): {total_valid:,}")
        print("[ratings] upsert complete.")

if __name__ == "__main__":
    main()
