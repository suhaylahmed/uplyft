import React from 'react';

const STARR_LABELS = [
    { key: 'situation', letter: 'S', label: 'Situation', color: 'var(--accent-primary)' },
    { key: 'task', letter: 'T', label: 'Task', color: 'var(--accent-deep)' },
    { key: 'action', letter: 'A', label: 'Action', color: 'var(--accent-primary)' },
    { key: 'result', letter: 'R', label: 'Result', color: 'var(--accent-green, #059669)' },
    { key: 'reflection', letter: '+R', label: 'Reflection', color: 'var(--accent-amber, #d97706)' },
];

const StarRStrategy = ({ strategies }) => {
    if (!strategies || strategies.length === 0) {
        return <p className="text-[var(--text-muted)] text-sm">No STAR+R strategies available</p>;
    }

    return (
        <div className="space-y-5">
            {strategies.map((strategy, i) => (
                <div
                    key={i}
                    className="border border-[var(--border-subtle)] rounded-xl p-5 bg-[var(--bg-secondary)] hover:border-[var(--border-active)] transition-colors duration-200"
                >
                    <div className="flex items-start gap-3 mb-4">
                        <span className="flex-shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-[var(--accent-primary)] to-[var(--accent-deep)] text-white text-sm font-semibold flex items-center justify-center">
                            {i + 1}
                        </span>
                        <div className="flex-1">
                            <p className="text-[var(--text-primary)] font-medium leading-relaxed">{strategy.question}</p>
                            {strategy.category && (
                                <span
                                    className="inline-block mt-1.5 text-xs font-medium px-2 py-0.5 rounded-md"
                                    style={{
                                        color: 'var(--accent-purple, #7c3aed)',
                                        backgroundColor: 'rgba(124, 58, 237, 0.08)',
                                    }}
                                >
                                    {strategy.category}
                                </span>
                            )}
                        </div>
                    </div>

                    <div className="space-y-3 ml-11">
                        {STARR_LABELS.map(({ key, letter, label, color }) => (
                            <div key={key} className="flex items-start gap-3">
                                <span
                                    className="flex-shrink-0 w-7 h-7 rounded-lg text-xs font-bold flex items-center justify-center"
                                    style={{
                                        color: color,
                                        backgroundColor: `color-mix(in srgb, ${color} 10%, transparent)`,
                                    }}
                                >
                                    {letter}
                                </span>
                                <div className="flex-1">
                                    <span className="text-xs font-semibold text-[var(--text-muted)] uppercase tracking-wider">{label}</span>
                                    <p className="text-sm text-[var(--text-secondary)] leading-relaxed mt-0.5">{strategy[key]}</p>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            ))}
        </div>
    );
};

export default StarRStrategy;
