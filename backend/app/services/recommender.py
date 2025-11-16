from __future__ import annotations
from typing import List, Dict, Any
import pandas as pd
from app.services.artifact import Artifact, MIN_COMMON_DEFAULT # noqa

def recommend_by_title(
    art: Artifact,
    seed_title: str,
    top_n: int = 10,
    min_common_ratings: int = MIN_COMMON_DEFAULT,
) -> List[Dict[str, Any]]:
    """
    Mirror the original approach:
      1) find users who rated the seed book (by lowercased title match)
      2) keep only their rows
      3) count ratings per other book; keep those with >= min_common_ratings
      4) pivot users x books (ratings)
      5) compute Pearson corr between seed book column and others
      6) return top-N

    Returns a list of {book_id, title, corr, avg_rating, ratings_from_seed_readers}
    """
    df = art.df
    if df.empty:
        return []

    seed = seed_title.strip().lower()
    # Users who rated the seed book
    seed_users = df.loc[df["title_lower"].eq(seed), "user_id"].dropna().unique()
    if len(seed_users) == 0:
        return []  # no one rated that title

    df_seed_users = df[df["user_id"].isin(seed_users)].copy()

    # Count how many of those seed_users rated each book (in terms of *title* as in the script)
    counts = (
        df_seed_users.groupby("title", as_index=False)["user_id"].count()
        .rename(columns={"user_id": "n_ratings"})
    )
    # Keep books with at least min_common_ratings
    keep_titles = counts.loc[counts["n_ratings"] >= min_common_ratings, "title"].tolist()
    if len(keep_titles) == 0:
        return []

    # Keep only rows for titles that pass the threshold
    filtered = df_seed_users[df_seed_users["title"].isin(keep_titles)][["user_id", "title", "rating"]].copy()

    # Group duplicates (same user may have multiple rows if editions existed) => take mean rating per (user, title)
    dedup = filtered.groupby(["user_id", "title"], as_index=False)["rating"].mean()

    # Make users x titles pivot
    pivot = dedup.pivot(index="user_id", columns="title", values="rating")

    # Ensure the seed column exists with *original casing*. We look for the exact original-cased title
    # that corresponds to the lowercased seed. Pick the most frequent original casing if multiple.
    seed_title_candidates = (
        df.loc[df["title_lower"].eq(seed), "title"]
        .value_counts()
        .index.tolist()
    )
    if not seed_title_candidates:
        return []

    seed_col = seed_title_candidates[0]  # most common original casing of the seed title

    if seed_col not in pivot.columns:
        return []

    # Compute Pearson correlation between the seed column and every other column
    # (pandas corr will skip rows with NaN automatically)
    seed_series = pivot[seed_col]
    corrs = []
    avg_ratings = []
    book_titles = []

    # Pre-compute average rating (across all users in filtered set) per title
    avg_per_title = dedup.groupby("title", as_index=False)["rating"].mean().set_index("title")["rating"].to_dict()

    for col in pivot.columns:
        if col == seed_col:
            continue
        book_titles.append(col)
        corrs.append(seed_series.corr(pivot[col]))
        avg_ratings.append(avg_per_title.get(col, float("nan")))

    out = pd.DataFrame(
        {
            "title": book_titles,
            "corr": corrs,
            "avg_rating": avg_ratings,
        }
    ).dropna(subset=["corr"])  # drop titles where correlation is undefined

    # Attach how many ratings from seed users each candidate had (the same 'counts' we computed)
    seed_counts = counts.set_index("title")["n_ratings"].to_dict()
    out["n_from_seed_users"] = out["title"].map(seed_counts).fillna(0).astype(int)

    # Sort by correlation desc, then by n_from_seed_users desc, then avg_rating desc
    out = out.sort_values(by=["corr", "n_from_seed_users", "avg_rating"], ascending=[False, False, False])

    # Map back to book_ids (pick the most frequent book_id for a title among seed users, or any as tie)
    # This mirrors the script’s title-centric approach while we still return a concrete book_id.
    title_to_book = (
        df_seed_users[df_seed_users["title"].isin(out["title"])]
        .groupby("title")["book_id"]
        .agg(lambda s: s.value_counts().index[0])
        .to_dict()
    )

    results = []
    for _, row in out.head(top_n).iterrows():
        bid = int(title_to_book.get(row["title"]))
        results.append(
            {
                "book_id": bid,
                "title": art.title_map.get(bid, row["title"]),
                "author": art.author_map.get(bid),
                "corr": float(row["corr"]),
                "avg_rating": float(row["avg_rating"]) if pd.notna(row["avg_rating"]) else None,
                "ratings_from_seed_readers": int(row["n_from_seed_users"]),
            }
        )
    return results