export interface Recommendation {
    book_id: number;
    title: string;
    author: string;
    corr: number;
    avg_rating: number | null;
    ratings_from_seed_readers: number;
}

export interface RefreshResult {
    ok: boolean;
    books: number;
    ratings: number;
}

export interface LoginResponse {
    access_token: string;
    token_type: string;
}

const API_BASE =
    import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function handleResponse<T>(resp: Response): Promise<T> {
    if (!resp.ok) {
        const text = await resp.text();
        throw new Error(`HTTP ${resp.status}: ${text}`);
    }
    return (await resp.json()) as T;
}

export async function getRecommendationsByTitle(
    title: string,
    n: number
): Promise<Recommendation[]> {
    const params = new URLSearchParams({
        title,
        n: String(n),
    });

    const resp = await fetch(
        `${API_BASE}/recommendations/by-title?${params.toString()}`
    );
    return handleResponse<Recommendation[]>(resp);
}

export async function adminLogin(
    username: string,
    password: string
): Promise<LoginResponse> {
    const resp = await fetch(`${API_BASE}/admin/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
    });
    return handleResponse<LoginResponse>(resp);
}

export async function refreshArtifact(
    token: string
): Promise<RefreshResult> {
    const resp = await fetch(`${API_BASE}/admin/refresh`, {
        method: "POST",
        headers: {
            Authorization: `Bearer ${token}`,
        },
    });
    return handleResponse<RefreshResult>(resp);
}

export interface MinCommonConfig {
    min_common_ratings: number;
}

export async function getMinCommon(
    token: string
): Promise<MinCommonConfig> {
    const resp = await fetch(`${API_BASE}/admin/settings/min-common`, {
        headers: {
            Authorization: `Bearer ${token}`,
        },
    });
    return handleResponse<MinCommonConfig>(resp);
}

export async function updateMinCommon(
    token: string,
    value: number
): Promise<MinCommonConfig> {
    const resp = await fetch(`${API_BASE}/admin/settings/min-common`, {
        method: "POST",
        headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ value }),
    });
    return handleResponse<MinCommonConfig>(resp);
}


export interface BookSuggestion {
    book_id: number;
    title: string;
    author: string | null;
}

export async function suggestBooks(
    q: string,
    limit = 10
): Promise<BookSuggestion[]> {
    if (!q || q.length < 2) {
        return [];
    }

    const params = new URLSearchParams({
        q,
        limit: String(limit),
    });

    const resp = await fetch(
        `${API_BASE}/recommendations/suggest-titles?${params.toString()}`
    );

    if (!resp.ok) {
        // For autocomplete, failing silently is fine
        return [];
    }

    return (await resp.json()) as BookSuggestion[];
}
