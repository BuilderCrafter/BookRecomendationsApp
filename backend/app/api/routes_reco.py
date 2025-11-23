from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field
from app.services.recommender import recommend_by_title # noqa
from app.core.cache import get_json, set_json # noqa
from app.core.settings import settings # noqa

router = APIRouter(prefix="/recommendations", tags=["recommendations"])

class RecoByTitleResponse(BaseModel):
    book_id: int
    title: str
    author: str
    corr: float = Field(..., description="Pearson correlation vs. the seed book")
    avg_rating: float | None = None
    ratings_from_seed_readers: int

@router.get("/by-title", response_model=list[RecoByTitleResponse])
def recommend(
    request: Request,
    title: str = Query(..., description="Seed book title (case-insensitive)"),
    n: int = Query(10, ge=1, le=50),
    min_ratings: int | None = Query(None, ge=0),
):
    # Use default min_ratings if none provided
    if min_ratings is None:
        min_ratings = settings.min_ratings

    # Get the in memory artifact and check if it exists
    art = request.app.state.artifact
    if art is None:
        raise HTTPException(status_code=503, detail="Artifact not built yet. Call /admin/refresh first.")

    # Normalize title, get artifact version create key
    ver = request.app.state.artifact_version
    norm_title = title.strip().lower()
    cache_key = f"reco:v{ver}:by_title:{norm_title}:n{n}:mc{min_ratings}"

    # fast path: get already cached recommendation
    cached = get_json(cache_key)
    if cached and isinstance(cached, dict) and isinstance(cached.get("items"), list):
        items = cached["items"]
        if len(items) >= n:
            return items[:n]

    # slow path: compute n items
    recs = recommend_by_title(art, seed_title=title, top_n=n, min_common_ratings=min_ratings)

    # if we had fewer cached, replace with the bigger list; else create new
    set_json(cache_key, {"items": recs}, ttl_sec=3600)
    return recs


class TitleSuggestion(BaseModel):
    book_id: int
    title: str
    author: str | None = None


@router.get("/suggest-titles", response_model=list[TitleSuggestion])
def suggest_titles(
    request: Request,
    q: str = Query(..., min_length=2, description="Partial book title"),
    limit: int = Query(10, ge=1, le=50),
):
    """
    Autocomplete suggestions using the in-memory artifact
    """
    art = request.app.state.artifact
    if art is None:
        raise HTTPException(
            status_code=503,
            detail="Artifact not built yet. Call /admin/refresh first.",
        )

    norm_q = q.strip().lower()
    if not norm_q:
        return []

    # Search in the in-memory title map
    matches: list[tuple[int, str]] = []
    for book_id, title in art.title_map.items():
        if norm_q==title[:len(norm_q)].lower():
            matches.append((book_id, title))

    # Simple sorting: alphabetical by title
    matches.sort(key=lambda x: x[1])

    suggestions: list[TitleSuggestion] = []
    for book_id, title in matches[:limit]:
        author = art.author_map.get(book_id)
        suggestions.append(
            TitleSuggestion(
                book_id=int(book_id),
                title=title,
                author=author,
            )
        )

    return suggestions

