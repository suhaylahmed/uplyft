import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Check, AlertTriangle } from 'lucide-react';
import { saveTailoredResume } from '../api/analyze';
import { TEMPLATES } from '../templates/index.js'; // ✅ added for local template preview
import { saveOptimizedResume, hasExistingDraft } from '../lib/resumeTransfer';

/**
 * Resume Preview component with copy and save functionality
 * Also supports Resume Builder live template preview when passed { resume, templateId }.
 */
const ResumePreview = ({
    // Existing props (tailored/optimized resume preview)
    resumeText,
    jobTitle,
    company,
    matchScore,
    savedResumeId,

    // ✅ New props (resume builder preview)
    resume,
    templateId
}) => {
    /**
     * ============================
     * MODE 1: Resume Builder Preview
     * ============================
     * If resume JSON is provided, render local template component preview.
     */
    if (resume && !resumeText) {
        const Template =
            (templateId && TEMPLATES?.[templateId]?.component) ||
            TEMPLATES?.ats_classic?.component;

        return (
            <div className="h-full w-full overflow-auto bg-[var(--bg-elevated)] p-6 rounded-xl border border-[var(--border-subtle)]">
                <div className="mx-auto" data-resume-preview>
                    {Template ? (
                        <Template resume={resume} />
                    ) : (
                        <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] p-6 text-sm text-[var(--text-secondary)]">
                            Template not found:{' '}
                            <span className="font-medium">{templateId}</span>
                        </div>
                    )}
                </div>
            </div>
        );
    }

    /**
     * ============================
     * MODE 2: Existing Optimized Resume Preview (UNCHANGED)
     * ============================
     */
    const navigate = useNavigate();
    const [copied, setCopied] = useState(false);
    const [isSaving, setIsSaving] = useState(false);
    const [saveSuccess, setSaveSuccess] = useState(false);
    const [isDownloading, setIsDownloading] = useState(false);
    const [showOverwriteConfirm, setShowOverwriteConfirm] = useState(false);

    const handleCopy = async () => {
        try {
            await navigator.clipboard.writeText(resumeText);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        } catch (err) {
            console.error('Failed to copy:', err);
        }
    };

    const handleSave = async () => {
        if (!savedResumeId) {
            alert('Please analyze and save the original resume first');
            return;
        }

        setIsSaving(true);
        try {
            await saveTailoredResume(savedResumeId, resumeText, jobTitle, company, matchScore);
            setSaveSuccess(true);
            setTimeout(() => setSaveSuccess(false), 3000);
        } catch (err) {
            console.error('Failed to save:', err);
            alert('Failed to save resume. Please try again.');
        } finally {
            setIsSaving(false);
        }
    };

    const handleDownload = () => {
        // Check if there's an existing draft
        if (hasExistingDraft()) {
            setShowOverwriteConfirm(true);
            return;
        }
        proceedWithDownload();
    };

    const proceedWithDownload = () => {
        setIsDownloading(true);

        // Save optimized resume to localStorage
        const result = saveOptimizedResume(resumeText, {
            jobTitle,
            company,
            matchScore,
            source: 'tailor-resume'
        });

        if (!result.success) {
            alert('Failed to transfer resume. Please try again.');
            setIsDownloading(false);
            return;
        }

        // Navigate to resume builder after a short delay to show loading state
        setTimeout(() => {
            setIsDownloading(false);
            navigate('/resume-builder');
        }, 500);
    };

    if (!resumeText) {
        return null;
    }

    const isAuthenticated = !!localStorage.getItem('authToken');

    const hasContent = resumeText && resumeText.trim().length > 0;

    return (
        <div className="relative">
            <div className="flex items-center justify-between mb-4">
                <h3 className="text-xl font-semibold text-primary">Optimized Resume</h3>
                <div className="flex gap-2 flex-wrap justify-end">
                    <button
                        onClick={handleDownload}
                        disabled={!hasContent || isDownloading}
                        className={`px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${!hasContent || isDownloading
                            ? 'bg-[var(--bg-elevated)] text-[var(--text-muted)] cursor-not-allowed'
                            : 'bg-gradient-to-r from-[#4a93db] to-[#2563b8] text-white hover:opacity-90'
                            }`}
                        title={!hasContent ? 'No resume content to download' : 'Open in Resume Builder'}
                    >
                        {isDownloading ? (
                            <span className="flex items-center gap-2">
                                <svg className="animate-spin h-4 w-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                                </svg>
                                Loading...
                            </span>
                        ) : (
                            'Download Resume'
                        )}
                    </button>
                    {isAuthenticated && savedResumeId && (
                        <button
                            onClick={handleSave}
                            disabled={isSaving}
                            className={`px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${saveSuccess
                                ? 'bg-green-100 text-green-600'
                                : 'bg-gradient-to-r from-[#4a93db] to-[#2563b8] text-white hover:opacity-90'
                                } disabled:opacity-50`}
                        >
                            {isSaving ? 'Saving...' : saveSuccess ? <span className="flex items-center gap-1"><Check className="w-4 h-4" /> Saved!</span> : 'Save to Dashboard'}
                        </button>
                    )}
                    <button
                        onClick={handleCopy}
                        className={`px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${copied
                            ? 'bg-green-100 text-green-600'
                            : 'bg-surface text-secondary hover:bg-[var(--bg-elevated)] hover:text-[#2563b8]'
                            }`}
                    >
                        {copied ? <span className="flex items-center gap-1"><Check className="w-4 h-4" /> Copied!</span> : 'Copy'}
                    </button>
                </div>
            </div>

            {!hasContent && (
                <div className="mb-4 p-3 bg-amber-50 border border-amber-200 rounded-lg text-sm text-amber-700 flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4 flex-shrink-0" />
                    No resume content available. Please complete the resume analysis first.
                </div>
            )}

            <div className="bg-[var(--bg-elevated)] rounded-xl p-6 border border-[var(--border-active)] max-h-96 overflow-y-auto">
                <pre className="whitespace-pre-wrap text-sm text-secondary font-sans leading-relaxed">
                    {resumeText || 'Your optimized resume will appear here...'}
                </pre>
            </div>

            {/* Overwrite Confirmation Modal */}
            {showOverwriteConfirm && (
                <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
                    <div className="bg-[var(--bg-secondary)] rounded-xl p-6 max-w-md w-full max-h-[90vh] overflow-y-auto">
                        <h4 className="text-lg font-semibold text-[var(--text-primary)] mb-2">Overwrite Existing Draft?</h4>
                        <p className="text-[var(--text-secondary)] mb-4">
                            You have an existing resume draft in the builder. Loading this optimized resume will overwrite your current work.
                        </p>
                        <div className="flex gap-3 justify-end">
                            <button
                                onClick={() => setShowOverwriteConfirm(false)}
                                className="px-4 py-2 rounded-lg text-sm font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] transition-colors"
                            >
                                Cancel
                            </button>
                            <button
                                onClick={() => {
                                    setShowOverwriteConfirm(false);
                                    proceedWithDownload();
                                }}
                                className="px-4 py-2 rounded-lg text-sm font-medium bg-gradient-to-r from-[#4a93db] to-[#2563b8] text-white hover:opacity-90 transition-opacity"
                            >
                                Continue & Overwrite
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

export default ResumePreview;