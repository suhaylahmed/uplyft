import React, { useState, useRef, useEffect } from 'react';
import { enhanceField } from '../api/enhanceField';

/**
 * AIEnhanceButton — a reusable button + inline suggestion panel
 * that enhances a single resume field with AI.
 *
 * Props:
 *   fieldText   — current value of the field
 *   section     — section name (summary, experience, project, education, skills)
 *   fieldLabel  — field type (bullet, description, detail)
 *   context     — optional metadata { role, company, project, institution, degree }
 *   onApply     — callback(newText) when user picks a suggestion
 */
const AIEnhanceButton = ({ fieldText, section, fieldLabel = '', context = {}, inferredRole = '', onApply }) => {
    const [isOpen, setIsOpen] = useState(false);
    const [isLoading, setIsLoading] = useState(false);
    const [suggestions, setSuggestions] = useState([]);
    const [error, setError] = useState(null);
    const panelRef = useRef(null);

    // Close panel on outside click
    useEffect(() => {
        if (!isOpen) return;
        const handleClick = (e) => {
            if (panelRef.current && !panelRef.current.contains(e.target)) {
                setIsOpen(false);
            }
        };
        document.addEventListener('mousedown', handleClick);
        return () => document.removeEventListener('mousedown', handleClick);
    }, [isOpen]);

    const handleEnhance = async () => {
        if (!fieldText || !fieldText.trim()) {
            setError('Write some text first, then enhance it.');
            setIsOpen(true);
            setSuggestions([]);
            return;
        }

        setIsOpen(true);
        setIsLoading(true);
        setError(null);
        setSuggestions([]);

        const result = await enhanceField({
            fieldText,
            section,
            fieldLabel,
            context,
            inferredRole,
        });

        setIsLoading(false);

        if (result.success && result.suggestions.length > 0) {
            setSuggestions(result.suggestions);
        } else {
            setError(result.error || "We couldn't generate suggestions right now. Please try again in a moment.");
        }
    };

    const handleApply = (text) => {
        onApply(text);
        setIsOpen(false);
        setSuggestions([]);
    };

    const handleRetry = () => {
        handleEnhance();
    };

    return (
        <div className="relative" ref={panelRef}>
            {/* Trigger Button */}
            <button
                type="button"
                onClick={handleEnhance}
                disabled={isLoading}
                className="inline-flex items-center gap-1 px-2 py-1 text-[11px] font-medium rounded-lg
                           bg-gradient-to-r from-[rgba(74,147,219,0.06)] to-[rgba(104,176,234,0.06)] text-[#4a93db]
                           border border-[rgba(74,147,219,0.2)] hover:border-[rgba(74,147,219,0.3)] hover:from-[rgba(74,147,219,0.1)] hover:to-[rgba(104,176,234,0.1)]
                           transition-all duration-200 disabled:opacity-50 disabled:cursor-wait
                           hover:shadow"
                title="Enhance this field with AI"
            >
                {isLoading ? (
                    <>
                        <svg className="w-3 h-3 animate-spin" fill="none" viewBox="0 0 24 24">
                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                        </svg>
                        Enhancing…
                    </>
                ) : (
                    <>
                        <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                                d="M13 10V3L4 14h7v7l9-11h-7z" />
                        </svg>
                        Enhance with AI
                    </>
                )}
            </button>

            {/* Suggestion Panel */}
            {isOpen && (
                <div className="absolute z-50 left-0 right-0 mt-2 bg-[var(--bg-secondary)] rounded-xl border border-[var(--border-subtle)]
                                animate-in fade-in slide-in-from-top-1 duration-200 overflow-hidden"
                    style={{ minWidth: '280px', maxWidth: '100%' }}>
                    {/* Header */}
                    <div className="flex items-center justify-between px-3 py-2 bg-gradient-to-r from-[rgba(74,147,219,0.06)] to-[rgba(104,176,234,0.06)] border-b border-[var(--border-subtle)]">
                        <span className="text-xs font-semibold text-[#4a93db] flex items-center gap-1">
                            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                                    d="M13 10V3L4 14h7v7l9-11h-7z" />
                            </svg>
                            AI Suggestions
                        </span>
                        <button
                            onClick={() => setIsOpen(false)}
                            className="text-[var(--text-muted)] hover:text-[var(--text-secondary)] transition-colors p-0.5"
                        >
                            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                            </svg>
                        </button>
                    </div>

                    {/* Content */}
                    <div className="p-3 max-h-72 overflow-y-auto" style={{ scrollbarWidth: 'thin' }}>
                        {/* Loading */}
                        {isLoading && (
                            <div className="flex flex-col items-center justify-center py-6 gap-2">
                                <div className="w-6 h-6 border-2 border-[rgba(74,147,219,0.3)] border-t-transparent rounded-full animate-spin" />
                                <p className="text-xs text-[var(--text-muted)]">Generating suggestions…</p>
                            </div>
                        )}

                        {/* Error */}
                        {!isLoading && error && (
                            <div className="text-center py-4 space-y-2">
                                <p className="text-xs text-red-500">{error}</p>
                                <button
                                    onClick={handleRetry}
                                    className="text-xs text-[#4a93db] hover:text-[#4a93db] font-medium underline"
                                >
                                    Try again
                                </button>
                            </div>
                        )}

                        {/* Suggestions */}
                        {!isLoading && !error && suggestions.length > 0 && (
                            <div className="space-y-2">
                                {suggestions.map((suggestion, idx) => (
                                    <div
                                        key={idx}
                                        className="group/suggestion p-2.5 rounded-lg border border-[var(--border-subtle)] hover:border-[rgba(74,147,219,0.2)]
                                                   hover:bg-[rgba(74,147,219,0.06)]/30 transition-all duration-150 cursor-pointer"
                                        onClick={() => handleApply(suggestion)}
                                    >
                                        <p className="text-xs text-[var(--text-secondary)] leading-relaxed">{suggestion}</p>
                                        <div className="flex items-center justify-end mt-1.5 opacity-0 group-hover/suggestion:opacity-100 transition-opacity">
                                            <span className="text-[10px] font-medium text-[#68b0ea] flex items-center gap-0.5">
                                                <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                                                </svg>
                                                Apply
                                            </span>
                                        </div>
                                    </div>
                                ))}

                                {/* Retry button */}
                                <div className="pt-1 border-t border-[var(--border-subtle)] mt-2">
                                    <button
                                        onClick={handleRetry}
                                        className="w-full text-xs text-[var(--text-muted)] hover:text-[#4a93db] py-1.5 flex items-center justify-center gap-1 transition-colors"
                                    >
                                        <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                                                d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                                        </svg>
                                        Regenerate
                                    </button>
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
};

export default AIEnhanceButton;
