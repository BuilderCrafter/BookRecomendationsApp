import React, { useEffect, useState } from "react";
import { adminLogin, refreshArtifact, getMinCommon, updateMinCommon } from "../api";

const AdminPanel: React.FC = () => {
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");

    const [token, setToken] = useState<string | null>(null);
    const [isLoggedIn, setIsLoggedIn] = useState(false);

    const [loginLoading, setLoginLoading] = useState(false);
    const [refreshLoading, setRefreshLoading] = useState(false);

    const [msg, setMsg] = useState<string | null>(null);
    const [type, setType] = useState<"ok" | "error" | null>(null);

    const [minCommon, setMinCommon] = useState<number | null>(null);
    const [minCommonDraft, setMinCommonDraft] = useState<string>("");
    const [minCommonLoading, setMinCommonLoading] = useState(false);
    const [minCommonSaving, setMinCommonSaving] = useState(false);

    useEffect(() => {
        const saved = localStorage.getItem("admin_token");
        if (saved) {
            setToken(saved);
            setIsLoggedIn(true);
        }
    }, []);

    useEffect(() => {
        if (isLoggedIn && token) {
            setMinCommonLoading(true);
            getMinCommon(token)
                .then((cfg) => {
                    setMinCommon(cfg.min_common_ratings);
                    setMinCommonDraft(String(cfg.min_common_ratings));
                })
                .catch((err: any) => {
                    const m = err instanceof Error ? err.message : String(err);
                    setMsg(m);
                    setType("error");
                })
                .finally(() => setMinCommonLoading(false));
        } else {
            setMinCommon(null);
            setMinCommonDraft("");
        }
    }, [isLoggedIn, token]);

    const handleLogin = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoginLoading(true);
        setMsg(null);
        setType(null);

        try {
            const res = await adminLogin(username.trim(), password);
            setToken(res.access_token);
            setIsLoggedIn(true);
            localStorage.setItem("admin_token", res.access_token);
            setPassword("");
        } catch (err: any) {
            const m = err instanceof Error ? err.message : String(err);
            setMsg(m);
            setType("error");
        } finally {
            setLoginLoading(false);
        }
    };

    const handleLogout = () => {
        setToken(null);
        setIsLoggedIn(false);
        localStorage.removeItem("admin_token");
        setMsg(null);
        setType(null);
    };

    const handleRefresh = async () => {
        if (!token) {
            setMsg("You must be logged in as admin to run this action.");
            setType("error");
            return;
        }

        setRefreshLoading(true);
        setMsg(null);
        setType(null);

        try {
            const res = await refreshArtifact(token);
            setMsg(
                `Artifact refreshed. Books: ${res.books}, ratings: ${res.ratings}.`
            );
            setType("ok");
        } catch (err: any) {
            const m = err instanceof Error ? err.message : String(err);
            setMsg(m);
            setType("error");

            if (m.includes("401") || m.includes("403")) {
                handleLogout();
            }
        } finally {
            setRefreshLoading(false);
        }
    };

    const handleSaveMinCommon = async () => {
        if (!token) return;

        const parsed = parseInt(minCommonDraft, 10);
        if (Number.isNaN(parsed) || parsed < 0) {
            setMsg("Please enter a non-negative integer for minimum reviews.");
            setType("error");
            return;
        }

        setMinCommonSaving(true);
        setMsg(null);
        setType(null);

        try {
            const cfg = await updateMinCommon(token, parsed);
            setMinCommon(cfg.min_common_ratings);
            setMinCommonDraft(String(cfg.min_common_ratings));
            setMsg(`Minimum reviews threshold set to ${cfg.min_common_ratings}.`);
            setType("ok");
        } catch (err: any) {
            const m = err instanceof Error ? err.message : String(err);
            setMsg(m);
            setType("error");
        } finally {
            setMinCommonSaving(false);
        }
    };

    return (
        <section className="panel">
            <h2>Admin</h2>

            {!isLoggedIn ? (
                <>
                    <form onSubmit={handleLogin} className="admin-form">
                        <div className="admin-fields">
                            <div className="admin-field-row">
                                <label htmlFor="admin-username">Username</label>
                                <input
                                    id="admin-username"
                                    type="text"
                                    autoComplete="username"
                                    value={username}
                                    onChange={(e) => setUsername(e.target.value)}
                                />
                            </div>

                            <div className="admin-field-row">
                                <label htmlFor="admin-password">Password</label>
                                <input
                                    id="admin-password"
                                    type="password"
                                    autoComplete="current-password"
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                />
                            </div>
                        </div>

                        {msg && type === "error" && (
                            <div className="admin-msg error">{msg}</div>
                        )}

                        <div className="admin-actions-row">
                            <button
                                type="submit"
                                disabled={loginLoading || !username || !password}
                            >
                                {loginLoading ? "Logging in..." : "Login"}
                            </button>
                        </div>
                    </form>
                </>
            ) : (
                <>

                    <ul className="recommendation-list admin-options">
                        <li className="recommendation-item">
                            <div className="rec-row">
                                <div className="rec-main">
                                    <div className="rec-title">
                                        Refresh recommendation artifact
                                    </div>
                                    <div className="rec-author admin-option-desc">
                                        Rebuilds the in-memory recommendation artifact from the
                                        database.
                                    </div>
                                </div>

                                <button
                                    type="button"
                                    onClick={handleRefresh}
                                    disabled={refreshLoading}
                                >
                                    {refreshLoading ? "Running..." : "Run"}
                                </button>
                            </div>
                        </li>

                        <li className="recommendation-item">
                            <div className="rec-row">
                                <div className="rec-main">
                                    <div className="rec-title">Minimum reviews threshold</div>
                                    <div className="rec-author admin-option-desc">
                                        Only books with at least this many ratings are considered.
                                    </div>

                                    <div className="admin-threshold-input">
                                        <input
                                            type="number"
                                            min={0}
                                            value={minCommonDraft}
                                            onChange={(e) => setMinCommonDraft(e.target.value)}
                                        />
                                        {minCommonLoading ? (
                                            <span className="admin-threshold-status">Loading…</span>
                                        ) : minCommon != null ? (
                                            <span className="admin-threshold-status">
                                              Current: {minCommon}
                                            </span>
                                        ) : null}
                                    </div>
                                </div>

                                <button
                                    type="button"
                                    onClick={handleSaveMinCommon}
                                    disabled={minCommonSaving || minCommonLoading}
                                >
                                    {minCommonSaving ? "Saving..." : "Save"}
                                </button>
                            </div>
                        </li>

                        {/* Add more admin actions later as more <li> items */}
                    </ul>

                    {msg && (
                        <div
                            className={
                                "admin-msg " + (type === "error" ? "error" : "ok")
                            }
                        >
                            {msg}
                        </div>
                    )}

                    <div className="admin-actions-row">
                        <button
                            type="button"
                            onClick={handleLogout}
                            className="secondary-btn"
                        >
                            Logout
                        </button>
                    </div>
                </>
            )}
        </section>
    );
};

export default AdminPanel;
