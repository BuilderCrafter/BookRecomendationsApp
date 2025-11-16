import React, { useState } from "react";
import { Routes, Route } from "react-router-dom";

import { Recommendation } from "./api";
import Layout from "./components/Layout";
import RecommendationForm from "./components/RecommendationForm";
import RecommendationTable from "./components/RecommendationTable";
import AdminPanel from "./components/AdminPanel";

const App: React.FC = () => {
    const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
    const [loading, setLoading] = useState(false);
    const [statusMessage, setStatusMessage] = useState<string | null>(null);
    const [statusType, setStatusType] = useState<"ok" | "error" | null>(null);

    const handleSearch = async (title: string, n: number) => {
        setLoading(true);
        setStatusMessage(null);
        setStatusType(null);
        setRecommendations([]);

        try {
            const data = await import("./api").then((m) =>
                m.getRecommendationsByTitle(title, n)
            );
            if (data.length === 0) {
                setStatusMessage("No recommendations for that title.");
                setStatusType("ok");
            } else {
                setStatusMessage(`Found ${data.length} recommendations.`);
                setStatusType("ok");
                setRecommendations(data);
            }
        } catch (err: any) {
            const msg = err instanceof Error ? err.message : String(err);
            setStatusMessage(msg);
            setStatusType("error");
        } finally {
            setLoading(false);
        }
    };

    return (
        <Routes>
            {/* Main recommendation page: "/" */}
            <Route
                path="/"
                element={
                    <Layout
                        statusMessage={statusMessage}
                        statusType={statusType}
                    >
                        <RecommendationForm onSearch={handleSearch} loading={loading} />
                        <RecommendationTable items={recommendations} />
                    </Layout>
                }
            />

            {/* Admin page: "/admin" */}
            <Route
                path="/admin"
                element={
                    <Layout statusMessage={null} statusType={null}>
                        <AdminPanel />
                    </Layout>
                }
            />
        </Routes>
    );
};

export default App;
