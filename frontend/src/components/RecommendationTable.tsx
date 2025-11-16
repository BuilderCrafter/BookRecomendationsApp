import React from "react";
import { Recommendation } from "../api";

interface Props {
    items: Recommendation[];
}

const getRatingClass = (value: number | null): string => {
    if (value == null || Number.isNaN(value)) {
        return "rating-na";
    }

    if (value < 3.5) return "rating-low";   // red
    if (value < 7) return "rating-mid";     // yellow
    return "rating-high";                   // green
};

const RecommendationTable: React.FC<Props> = ({ items }) => {
    if (!items.length) return null;

    return (
        <section className="panel">
            <ul className="recommendation-list">
                {items.map((rec, i) => {
                    const rating = rec.avg_rating;
                    const ratingText =
                        rating != null && !Number.isNaN(rating)
                            ? rating.toFixed(2)
                            : "N/A";

                    return (
                        <li className="recommendation-item" key={rec.book_id + "-" + i}>
                            <div className="rec-row">

                                <div className="rec-main">
                                    <div className="rec-title">{rec.title}</div>
                                    <div className="rec-author">{rec.author}</div>
                                </div>

                                <div className="rating-wrapper">
                                    <span className="rating-label">Rating</span>
                                    <div
                                        className={
                                            "rating-badge " + getRatingClass(rec.avg_rating)
                                        }
                                    >
                                        {ratingText}
                                    </div>
                                </div>
                            </div>
                        </li>
                    );
                })}
            </ul>
        </section>
    );
};

export default RecommendationTable;
