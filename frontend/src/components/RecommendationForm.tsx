import React, { useEffect, useState } from "react";
import { suggestBooks, BookSuggestion } from "../api";

interface Props {
    onSearch: (title: string, n: number) => void;
    loading: boolean;
}

const RecommendationForm: React.FC<Props> = ({ onSearch, loading }) => {
    const [title, setTitle] = useState("");
    const [n, setN] = useState(10); // default 10

    const [suggestions, setSuggestions] = useState<BookSuggestion[]>([]);
    const [showSuggestions, setShowSuggestions] = useState(false);
    const [isSuggestLoading, setIsSuggestLoading] = useState(false);

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!title.trim()) return;
        setShowSuggestions(false);
        onSearch(title.trim(), n);
    };

    // Debounced suggestions when title changes
    useEffect(() => {
        if (!title || title.length < 2) {
            setSuggestions([]);
            setShowSuggestions(false);
            return;
        }

        let cancelled = false;
        setIsSuggestLoading(true);

        const handle = setTimeout(() => {
            suggestBooks(title, 10)
                .then((res) => {
                    if (cancelled) return;
                    setSuggestions(res);
                    setShowSuggestions(res.length > 0);
                    setIsSuggestLoading(false);
                })
                .catch(() => {
                    if (cancelled) return;
                    setSuggestions([]);
                    setShowSuggestions(false);
                    setIsSuggestLoading(false);
                });
        }, 250); // 250ms debounce

        return () => {
            cancelled = true;
            clearTimeout(handle);
        };
    }, [title]);

    const handleSelectSuggestion = (s: BookSuggestion) => {
        setTitle(s.title);
        setShowSuggestions(false);
    };

    const handleInputBlur = () => {
        // allow click on suggestion to register first
        setTimeout(() => setShowSuggestions(false), 150);
    };

    const handleInputKeyDown: React.KeyboardEventHandler<HTMLInputElement> = (e) => {
        if (e.key === "Enter") {
            // form submit will be triggered, but we also hide suggestions
            setShowSuggestions(false);
        }
    };

    return (
        <section className="panel">
            <form onSubmit={handleSubmit} className="form-grid">

                {/* Title + suggestions */}
                <label className="title-input-wrapper">
                    <input
                        type="text"
                        placeholder="Book title"
                        value={title}
                        onChange={(e) => {
                            setTitle(e.target.value);
                            setShowSuggestions(true);
                        }}
                        onFocus={() => {
                            if (suggestions.length > 0) {
                                setShowSuggestions(true);
                            }
                        }}
                        onBlur={handleInputBlur}
                        onKeyDown={handleInputKeyDown}
                    />

                    {isSuggestLoading && (
                        <div className="suggestions-spinner">…</div>
                    )}

                    {showSuggestions && suggestions.length > 0 && (
                        <ul className="suggestions-dropdown">
                            {suggestions.map((s) => (
                                <li
                                    key={s.book_id}
                                    className="suggestion-item"
                                    onMouseDown={(e) => {
                                        // prevent blur from firing before click
                                        e.preventDefault();
                                        handleSelectSuggestion(s);
                                    }}
                                >
                                    <div className="suggestion-title">{s.title}</div>
                                    {s.author && (
                                        <div className="suggestion-author">
                                            {s.author}
                                        </div>
                                    )}
                                </li>
                            ))}
                        </ul>
                    )}
                </label>

                {/* Number of recommendations */}
                <label>
                    <select
                        value={n}
                        onChange={(e) => setN(Number(e.target.value))}
                    >
                        <option value={10}>10</option>
                        <option value={20}>20</option>
                        <option value={50}>50</option>
                    </select>
                </label>

                {/* Search button */}
                <button type="submit" disabled={loading || !title.trim()}>
                    {loading ? "Loading..." : "Search"}
                </button>
            </form>
        </section>
    );
};

export default RecommendationForm;
