import React from 'react';

/**
 * ATS Keywords display component
 */
const AtsKeywords = ({ keywords }) => {
    if (!keywords || keywords.length === 0) {
        return null;
    }

    return (
        <div>
            <h3 className="text-xl font-semibold mb-4 text-primary">ATS Keywords</h3>
            <p className="text-sm text-muted mb-4">
                Include these keywords in your resume to improve your ATS score
            </p>
            <div className="flex flex-wrap gap-2">
                {keywords.map((keyword, i) => (
                    <span
                        key={i}
                        className="px-3 py-1.5 rounded-lg text-sm font-medium bg-[var(--bg-elevated)] text-[var(--accent-primary)] border border-[var(--border-active)]"
                    >
                        {keyword}
                    </span>
                ))}
            </div>
        </div>
    );
};

export default AtsKeywords;
