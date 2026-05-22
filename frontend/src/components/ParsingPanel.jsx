import React, { useState, useEffect } from 'react';

/**
 * Parsing Panel - shows animated bullet points during parsing
 */
const ParsingPanel = ({ title, bullets, isActive }) => {
    const [visibleCount, setVisibleCount] = useState(0);

    useEffect(() => {
        if (isActive && bullets.length > 0) {
            setVisibleCount(0);
            const interval = setInterval(() => {
                setVisibleCount(prev => {
                    if (prev >= bullets.length) {
                        clearInterval(interval);
                        return prev;
                    }
                    return prev + 1;
                });
            }, 600);
            return () => clearInterval(interval);
        }
    }, [bullets, isActive]);

    return (
        <div className="font-parsing">
            <h4 className="text-lg font-semibold mb-4 text-primary font-sans">{title}</h4>
            <ul className="space-y-3">
                {bullets.slice(0, visibleCount).map((bullet, i) => (
                    <li
                        key={i}
                        className="flex items-start gap-3 p-3 bg-[var(--bg-elevated)] rounded-lg animate-fade-up"
                        style={{ animationDelay: `${i * 100}ms` }}
                    >
                        <span className="text-[#2563b8] mt-0.5">•</span>
                        <span className="text-secondary text-sm">{bullet}</span>
                    </li>
                ))}
            </ul>
            {isActive && visibleCount < bullets.length && (
                <div className="mt-4 flex items-center gap-2 text-muted text-sm">
                    <div className="w-4 h-4 border-2 border-[var(--border-active)] border-t-transparent rounded-full animate-spin" />
                    <span>Parsing...</span>
                </div>
            )}
        </div>
    );
};

export default ParsingPanel;