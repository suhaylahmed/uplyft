import React, { useState, useEffect } from 'react';
import { X, Sparkles, Check, Loader2, Zap } from 'lucide-react';

/**
 * SkillSelectionModal — Inline popup for selecting missing keywords
 * 
 * Shows categorized missing keywords from JD analysis.
 * User selects which skills they actually have.
 * Supports "Let AI Decide" auto-selection and enhancement mode choice.
 */
const SkillSelectionModal = ({
    isOpen,
    onClose,
    keywordCategories = [],
    requirements = [],
    onSubmit,
    onAutoSelect,
    isAutoSelecting = false,
    isSubmitting = false,
}) => {
    const [selectedKeywords, setSelectedKeywords] = useState(new Set());
    const [examples, setExamples] = useState({});
    const [enhancementMode, setEnhancementMode] = useState('full');

    // Reset selections when modal opens with new data
    useEffect(() => {
        if (isOpen) {
            setSelectedKeywords(new Set());
            setExamples({});
            setEnhancementMode('full');
        }
    }, [isOpen]);

    if (!isOpen) return null;

    const toggleKeyword = (keyword) => {
        setSelectedKeywords((prev) => {
            const next = new Set(prev);
            if (next.has(keyword)) {
                next.delete(keyword);
            } else {
                next.add(keyword);
            }
            return next;
        });
    };

    const selectAllInCategory = (keywords) => {
        setSelectedKeywords((prev) => {
            const next = new Set(prev);
            keywords.forEach((kw) => next.add(kw));
            return next;
        });
    };

    const deselectAllInCategory = (keywords) => {
        setSelectedKeywords((prev) => {
            const next = new Set(prev);
            keywords.forEach((kw) => next.delete(kw));
            return next;
        });
    };

    const handleAutoSelect = async () => {
        const result = await onAutoSelect();
        if (result && result.length > 0) {
            setSelectedKeywords(new Set(result));
        }
    };

    const handleSubmit = () => {
        onSubmit({
            selectedKeywords: Array.from(selectedKeywords),
            enhancementMode,
            examples,
        });
    };

    const allCategorySelected = (keywords) =>
        keywords.every((kw) => selectedKeywords.has(kw));

    const totalMissing = requirements.filter((term) => !term.evidence).length;
    const totalSelected = selectedKeywords.size;

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center">
            {/* Backdrop */}
            <div
                className="absolute inset-0 bg-black/50 backdrop-blur-sm"
                onClick={onClose}
            />

            {/* Modal */}
            <div role="dialog" aria-modal="true" aria-labelledby="keyword-review-title" className="relative bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] shadow-2xl max-w-2xl w-full mx-4 max-h-[85vh] overflow-hidden flex flex-col">
                {/* Header */}
                <div className="flex items-center justify-between p-6 border-b border-[var(--border-subtle)]">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-full bg-[#2563b8]/10 flex items-center justify-center">
                            <Zap className="w-5 h-5 text-[#2563b8]" />
                        </div>
                        <div>
                            <h3 id="keyword-review-title" className="text-lg font-semibold text-[var(--text-primary)]">
                                Review Job Keywords
                            </h3>
                            <p className="text-sm text-[var(--text-muted)]">
                                {totalMissing === 1 ? '1 keyword from the JD is' : `${totalMissing} keywords from the JD are`} missing from your resume
                            </p>
                        </div>
                    </div>
                    <button
                        onClick={onClose}
                        className="p-2 rounded-lg hover:bg-[var(--bg-elevated)] transition-colors"
                    >
                        <X className="w-5 h-5 text-[var(--text-muted)]" />
                    </button>
                </div>

                {/* Description */}
                <div className="px-6 pt-4">
                    <p className="text-sm text-[var(--text-secondary)]">
                        Select the terms you want to review. If your resume has no evidence for a skill, add a real example of where you used it.
                    </p>
                </div>

                {/* Keyword Categories (scrollable) */}
                <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
                    {keywordCategories.map((category) => (
                        <div
                            key={category.category}
                            className="bg-[var(--bg-elevated)] rounded-xl p-4 border border-[var(--border-subtle)]"
                        >
                            <div className="flex items-center justify-between mb-3">
                                <h4 className="text-sm font-medium text-[var(--text-primary)]">
                                    {category.display_name}
                                </h4>
                                <button
                                    onClick={() =>
                                        allCategorySelected(category.keywords)
                                            ? deselectAllInCategory(category.keywords)
                                            : selectAllInCategory(category.keywords)
                                    }
                                    className="text-xs text-[#2563b8] hover:text-[#1d4f94] font-medium transition-colors"
                                >
                                    {allCategorySelected(category.keywords) ? 'Deselect All' : 'Select All'}
                                </button>
                            </div>
                            <div className="flex flex-wrap gap-2">
                                {category.keywords.map((keyword) => (
                                    <button
                                        key={keyword}
                                        onClick={() => toggleKeyword(keyword)}
                                        aria-pressed={selectedKeywords.has(keyword)}
                                        className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all border ${
                                            selectedKeywords.has(keyword)
                                                ? 'bg-[#2563b8] text-white border-[#2563b8] shadow-sm'
                                                : 'bg-[var(--bg-secondary)] text-[var(--text-secondary)] border-[var(--border-subtle)] hover:border-[#2563b8]/50 hover:text-[#2563b8]'
                                        }`}
                                    >
                                        {selectedKeywords.has(keyword) && (
                                            <Check className="w-3 h-3 inline mr-1" />
                                        )}
                                        {keyword}
                                    </button>
                                ))}
                            </div>
                        </div>
                    ))}

                    {requirements.filter((term) => selectedKeywords.has(term.keyword)).map((term) => (
                        <div key={term.id} className="rounded-xl border border-[var(--border-subtle)] p-4 text-sm text-secondary">
                            <p className="font-semibold text-primary">{term.keyword}</p>
                            <p className="mt-1">{term.source}</p>
                            {term.evidence ? <p className="mt-2">Resume evidence · {term.evidence}</p> : (
                                <label className="mt-2 block">
                                    What did you do with {term.keyword}, and in which project or role?
                                    <textarea className="mt-1 w-full rounded-md border border-[var(--border-subtle)] bg-[var(--bg-secondary)] p-2" rows={2} maxLength={340}
                                        value={examples[term.id] || ''} onChange={(event) => setExamples({ ...examples, [term.id]: event.target.value })} />
                                </label>
                            )}
                        </div>
                    ))}

                    {keywordCategories.length === 0 && (
                        <div className="text-center py-8 text-[var(--text-muted)]">
                            <p>No specific skill keywords were found in this posting. Full Enhancement can still tailor your wording to it.</p>
                        </div>
                    )}
                </div>

                {/* Enhancement Mode Selector */}
                <div className="px-6 py-4 border-t border-[var(--border-subtle)]">
                    <p className="text-xs font-medium text-[var(--text-muted)] uppercase tracking-wide mb-3">
                        Enhancement Mode
                    </p>
                    <div className="flex gap-3">
                        <label
                            className={`flex-1 flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-all ${
                                enhancementMode === 'keywords_grammar'
                                    ? 'border-[#2563b8] bg-[#2563b8]/5'
                                    : 'border-[var(--border-subtle)] hover:border-[var(--border-active)]'
                            }`}
                        >
                            <input
                                type="radio"
                                name="enhancement_mode"
                                value="keywords_grammar"
                                checked={enhancementMode === 'keywords_grammar'}
                                onChange={(e) => setEnhancementMode(e.target.value)}
                                className="sr-only"
                            />
                            <div className={`w-4 h-4 rounded-full border-2 flex items-center justify-center ${
                                enhancementMode === 'keywords_grammar' ? 'border-[#2563b8]' : 'border-[var(--text-muted)]'
                            }`}>
                                {enhancementMode === 'keywords_grammar' && (
                                    <div className="w-2 h-2 rounded-full bg-[#2563b8]" />
                                )}
                            </div>
                            <div>
                                <p className="text-sm font-medium text-[var(--text-primary)]">Keywords & Grammar Only</p>
                                <p className="text-xs text-[var(--text-muted)]">Matches the posting's skill names, minimal changes</p>
                            </div>
                        </label>
                        <label
                            className={`flex-1 flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-all ${
                                enhancementMode === 'full'
                                    ? 'border-[#2563b8] bg-[#2563b8]/5'
                                    : 'border-[var(--border-subtle)] hover:border-[var(--border-active)]'
                            }`}
                        >
                            <input
                                type="radio"
                                name="enhancement_mode"
                                value="full"
                                checked={enhancementMode === 'full'}
                                onChange={(e) => setEnhancementMode(e.target.value)}
                                className="sr-only"
                            />
                            <div className={`w-4 h-4 rounded-full border-2 flex items-center justify-center ${
                                enhancementMode === 'full' ? 'border-[#2563b8]' : 'border-[var(--text-muted)]'
                            }`}>
                                {enhancementMode === 'full' && (
                                    <div className="w-2 h-2 rounded-full bg-[#2563b8]" />
                                )}
                            </div>
                            <div>
                                <p className="text-sm font-medium text-[var(--text-primary)]">Full Enhancement</p>
                                <p className="text-xs text-[var(--text-muted)]">Rewrites your bullets around this job, using only your facts</p>
                            </div>
                        </label>
                    </div>
                </div>

                {/* Actions */}
                <div className="p-6 border-t border-[var(--border-subtle)] flex items-center gap-3">
                    <button
                        onClick={handleAutoSelect}
                        disabled={isAutoSelecting || isSubmitting}
                        className="flex items-center gap-2 px-4 py-2.5 rounded-xl border border-[var(--border-subtle)] text-sm font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] transition-all disabled:opacity-50"
                    >
                        {isAutoSelecting ? (
                            <Loader2 className="w-4 h-4 animate-spin" />
                        ) : (
                            <Sparkles className="w-4 h-4" />
                        )}
                        {isAutoSelecting ? 'Analyzing...' : 'Select supported terms'}
                    </button>

                    <div className="flex-1" />

                    <button
                        onClick={onClose}
                        className="px-4 py-2.5 rounded-xl text-sm font-medium text-[var(--text-muted)] hover:text-[var(--text-secondary)] transition-colors"
                    >
                        Skip
                    </button>

                    <button
                        onClick={handleSubmit}
                        disabled={isSubmitting || (totalSelected === 0 && enhancementMode !== 'full')}
                        className="flex items-center gap-2 px-6 py-2.5 rounded-xl bg-[#2563b8] text-white text-sm font-medium hover:bg-[#1d4f94] transition-all disabled:opacity-50 disabled:cursor-not-allowed shadow-sm"
                    >
                        {isSubmitting ? (
                            <>
                                <Loader2 className="w-4 h-4 animate-spin" />
                                Tailoring...
                            </>
                        ) : (
                            <>
                                <Sparkles className="w-4 h-4" />
                                Tailor My Resume{totalSelected > 0 && ` (${totalSelected})`}
                            </>
                        )}
                    </button>
                </div>
            </div>
        </div>
    );
};

export default SkillSelectionModal;
