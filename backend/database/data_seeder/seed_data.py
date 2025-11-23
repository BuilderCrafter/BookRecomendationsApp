import io, argparse, pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Connection
from database.db import engine # noqa
from database.data_seeder.title_cleaning import title_clean # noqa
from database.data_seeder.author_cleaning import author_clean # noqa
from database.data_seeder.publisher_cleaning import publisher_clean # noqa

# Dataset specifics
DEFAULT_SEP = ";"
DEFAULT_ENCODING = "latin-1"

def load_books_df(path: str, sep: str, encoding: str) -> pd.DataFrame:
    """
    Loads book data from .CSV into pandas dataframe. Cleans the author, title, publisher and publishing year data.
    Drops the image_url columns.
    """
    # Read CSV
    df = pd.read_csv(path, sep=sep, encoding=encoding, on_bad_lines="skip", low_memory=False)

    # Rename columns of interest
    colmap = {
        "ISBN": "isbn",
        "Book-Title": "title",
        "Book-Author": "author",
        "Year-Of-Publication": "pub_year",
        "Publisher": "publisher",
    }
    df = df.rename(columns={k: v for k, v in colmap.items() if k in df.columns})

    # Data cleaning
    df["title"] = df['title'].apply(title_clean)
    df["author"] = df["author"].apply(author_clean)
    df["publisher"] = df["publisher"].apply(publisher_clean)
    df["pub_year"] = pd.to_numeric(df["pub_year"], errors="coerce").fillna(0).astype("Int64")

    # Ensure ISBN exists
    df["isbn"] = df["isbn"].astype("string").str.strip()
    df = df[df["isbn"].notna() & (df["isbn"] != "")]

    # Deduplicate ISBN
    df = df.drop_duplicates(subset=["isbn"], keep="first")

    cols = [
        "isbn", "title", "author",
        "pub_year", "publisher",
    ]
    return df[cols]

def load_ratings_df(conn: Connection, ratings_path: str, sep: str, encoding: str)-> tuple[pd.DataFrame, int]:
    """
    Load ratings data from into pandas dataframe. Cleans it and maps ISBN -> book_id.
    """
    # Read CSV
    df = pd.read_csv( ratings_path, sep=sep, encoding=encoding, on_bad_lines="skip", low_memory=False)

    # Rename columns
    df = df.rename(
        columns={
            "User-ID": "user_id",
            "ISBN": "isbn",
            "Book-Rating": "rating",
        }
    )

    # Coerce types
    df["user_id"] = pd.to_numeric(df["user_id"], errors="coerce").astype("Int64")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce").astype("Int64")

    total_in = len(df)

    # Keep only valid user_id and rating 1..10 (drops zeros and junk)
    df = df[df["user_id"].notna() & df["rating"].notna()].copy()
    df = df[(df["rating"] >= 1) & (df["rating"] <= 10)]

    # Build isbn -> book_id map from DB (only rows with nonempty ISBN)
    isbn_map_df = pd.read_sql(
        text(
            "SELECT isbn, book_id "
            "FROM books "
            "WHERE isbn IS NOT NULL AND isbn <> ''"
        ),
        conn,
    )
    isbn_map_df["isbn"] = isbn_map_df["isbn"].astype("string")

    # Map to book_id
    df = df.merge(isbn_map_df, on="isbn", how="left")

    # Keep only rows that resolved to a book_id
    df = df[df["book_id"].notna()].copy()

    # Final payload: user_id, book_id, rating
    out = pd.DataFrame(
        {
            "user_id": df["user_id"].astype("Int64"),
            "book_id": df["book_id"].astype("Int64"),
            "rating": df["rating"].astype("Int64"),
        }
    )

    return out, total_in


def copy_dataframe_into_sql(conn: Connection, df: pd.DataFrame, table: str):
    """
    COPY FROM STDIN using psycopg3 copy protocol.
    Writes df[columns] into target table.
    """
    # Create data byte buffer
    buf = io.StringIO()

    # write CSV (no header), empty fields -> '' (we map '' to NULL in COPY)
    df.to_csv(buf, index=False, header=False, sep=",", na_rep="")
    csv_bytes = buf.getvalue().encode("utf-8")

    raw = conn.connection  # psycopg.Connection
    collist = ", ".join([f'"{c}"' for c in df.columns])
    sql = f"COPY {table} ({collist}) FROM STDIN WITH (FORMAT CSV, DELIMITER ',', NULL '')"

    # psycopg3: use cursor.copy(...) context manager and write bytes
    with raw.cursor() as cur:
        with cur.copy(sql) as cp:
            cp.write(csv_bytes)


def dedupe_books_and_merge_ratings():
    """
    Collapse duplicate books (same title) into the oldest edition and
    rebuild both books and ratings tables from canonical data.

    - Canonical book per title = smallest non-zero pub_year; if all are
      0/NULL, the smallest book_id wins.
    """
    with engine.begin() as conn:
        # 1) Build book -> canonical_book mapping for every book row
        conn.execute(text("""
            CREATE TEMP TABLE book_canonical_map AS
            WITH ranked AS (
                SELECT
                    book_id,
                    title,
                    pub_year,
                    ROW_NUMBER() OVER (
                        PARTITION BY title
                        ORDER BY
                            CASE
                                WHEN pub_year IS NULL OR pub_year = 0 THEN 1
                                ELSE 0
                            END,
                            pub_year,
                            book_id
                    ) AS rn
                FROM books
            ),
            canonical AS (
                SELECT
                    book_id AS canonical_book_id,
                    title
                FROM ranked
                WHERE rn = 1
            )
            SELECT
                r.book_id,
                c.canonical_book_id
            FROM ranked r
            JOIN canonical c
              ON r.title = c.title;
        """))

        dupes = conn.execute(text("""
            SELECT COUNT(*) FROM book_canonical_map
            WHERE canonical_book_id <> book_id;
        """)).scalar()

        print(f"[dedupe] found {dupes} duplicate book IDs by title. Merging duplicates")

        if dupes and dupes > 0:
            # Canonical books snapshot: one row per canonical_book_id
            conn.execute(text("""
                CREATE TEMP TABLE books_canonical AS
                SELECT DISTINCT ON (m.canonical_book_id)
                    b.book_id,
                    b.isbn,
                    b.title,
                    b.author,
                    b.pub_year,
                    b.publisher
                FROM books b
                JOIN book_canonical_map m
                  ON b.book_id = m.canonical_book_id
                ORDER BY m.canonical_book_id;
            """))

            # Merged ratings snapshot: map to canonical book_ids & collapse duplicates
            conn.execute(text("""
                CREATE TEMP TABLE ratings_merged AS
                WITH mapped AS (
                    SELECT
                        r.user_id,
                        COALESCE(m.canonical_book_id, r.book_id) AS book_id,
                        r.rating
                    FROM ratings r
                    LEFT JOIN book_canonical_map m
                      ON r.book_id = m.book_id
                )
                SELECT
                    user_id,
                    book_id,
                    MAX(rating) AS rating   -- or AVG(rating) if you prefer
                FROM mapped
                GROUP BY user_id, book_id;
            """))

            # Truncate both tables
            conn.execute(text("TRUNCATE TABLE ratings, books;"))

            # Refill from canonical snapshots
            conn.execute(text("""
                INSERT INTO books (book_id, isbn, title, author, pub_year, publisher)
                SELECT
                    book_id, isbn, title, author, pub_year, publisher
                FROM books_canonical;
            """))

            conn.execute(text("""
                INSERT INTO ratings (user_id, book_id, rating)
                SELECT user_id, book_id, rating
                FROM ratings_merged;
            """))

            # Fix the sequence on books.book_id so future inserts work
            conn.execute(text("""
                SELECT setval(
                    pg_get_serial_sequence('books', 'book_id'),
                    COALESCE((SELECT MAX(book_id) FROM books), 1),
                    true
                );
            """))

            # Clean up temp tables
            conn.execute(text("DROP TABLE ratings_merged;"))
            conn.execute(text("DROP TABLE books_canonical;"))

        # Drop mapping
        conn.execute(text("DROP TABLE IF EXISTS book_canonical_map;"))



def main():
    # Call arguments
    ap = argparse.ArgumentParser(description="Bulk seed books and ratings (cp1251, ';').")
    ap.add_argument("--books", required=True)
    ap.add_argument("--ratings", required=True)
    ap.add_argument("--sep", default=DEFAULT_SEP)
    ap.add_argument("--encoding", default=DEFAULT_ENCODING)
    args = ap.parse_args()

    # Load and clean books
    with engine.begin() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM books")).scalar()
    if count and count >0:
        print("[books] table already has data; skipping seeding")
    else:
        print(f"[books] {args.books} (sep='{args.sep}', enc='{args.encoding}')")
        books_df = load_books_df(args.books, args.sep, args.encoding)
        print(f"[books] rows after clean/dedupe: {len(books_df):,}")
        with engine.begin() as conn:
            copy_dataframe_into_sql(conn, books_df, "books")
        print("[books] COPY complete.")

    # Load and clean ratings
    with engine.begin() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM ratings")).scalar()
    if count and count > 0:
        print("[ratings] table already has data; skipping seeding")
    else:
        print(f"[ratings] {args.ratings} (sep='{args.sep}', enc='{args.encoding}')")
        with engine.begin() as conn:
            ratings_df, total_in = load_ratings_df( conn, args.ratings, args.sep, args.encoding)
            print(f"[ratings] read: {total_in:,} | valid (1..10): {len(ratings_df):,}")
            copy_dataframe_into_sql(conn, ratings_df, "ratings")
        print("[ratings] COPY complete.")

    # Remove books with duplicate titles
    dedupe_books_and_merge_ratings()

    print("Finished seeding the db")

if __name__ == "__main__":
    main()
