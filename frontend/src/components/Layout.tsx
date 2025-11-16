import React from "react";

interface LayoutProps {
    statusMessage: string | null;
    statusType: "ok" | "error" | null;
    children: React.ReactNode;
}

const Layout: React.FC<LayoutProps> = ({
                                           statusMessage,
                                           statusType,
                                           children,
                                       }) => {
    return (
        <>
            {/* Full-width top bar */}
            <div className="top-bar">
                <header>
                    <h1>Book recommendation app</h1>
                </header>
            </div>

            {/* Centered content container */}
            <div className="app">

                <main>
                    {statusMessage && (
                        <div
                            className={
                                "status-banner " +
                                (statusType === "error" ? "error" : "ok")
                            }
                        >
                            {statusMessage}
                        </div>
                    )}
                    {children}
                </main>
            </div>
        </>
    );
};

export default Layout;
