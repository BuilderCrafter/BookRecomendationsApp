import React, { useState } from "react";

interface Props {
    onSearch: (title: string, n: number) => void;
    loading: boolean;
}

const RecommendationForm: React.FC<Props> = ({ onSearch, loading }) => {
    const [title, setTitle] = useState("");
    const [n, setN] = useState(10); // default 10

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!title.trim()) return;
        onSearch(title.trim(), n);
    };

    return (
        <section className="panel">
            <form onSubmit={handleSubmit} className="form-grid">

                <label>
                    <input
                        type="text"
                        placeholder="Book title"
                        value={title}
                        onChange={(e) => setTitle(e.target.value)}
                    />
                </label>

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

                <button type="submit" disabled={loading || !title.trim()}>
                    {loading ? "Loading..." : "Search"}
                </button>
            </form>
        </section>
    );
};

export default RecommendationForm;
