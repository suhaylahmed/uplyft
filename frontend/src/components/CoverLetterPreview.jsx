import React, { useState } from 'react';
import { Check } from 'lucide-react';
import { saveTailoredResume } from '../api/analyze';

/**
 * Cover Letter Preview component with copy and save functionality
 */
const CoverLetterPreview = ({ coverLetter, jobTitle, company, savedResumeId }) => {
    const [copied, setCopied] = useState(false);
    const [isSaving, setIsSaving] = useState(false);
    const [saveSuccess, setSaveSuccess] = useState(false);

    const handleCopy = async () => {
        try {
            await navigator.clipboard.writeText(coverLetter);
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
            // Save cover letter as a version with a special name
            await saveTailoredResume(
                savedResumeId,
                coverLetter,
                jobTitle ? `${jobTitle} - Cover Letter` : 'Cover Letter',
                company,
                null
            );
            setSaveSuccess(true);
            setTimeout(() => setSaveSuccess(false), 3000);
        } catch (err) {
            console.error('Failed to save:', err);
            alert('Failed to save cover letter. Please try again.');
        } finally {
            setIsSaving(false);
        }
    };

    if (!coverLetter) {
        return null;
    }

    const isAuthenticated = !!localStorage.getItem('authToken');

    return (
        <div>
            <div className="flex items-center justify-between mb-4">
                <h3 className="text-xl font-semibold text-primary">Cover Letter</h3>
                <div className="flex gap-2">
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
                            : 'bg-surface text-secondary hover:bg-[var(--bg-elevated)] hover:text-[#4a93db]'
                            }`}
                    >
                        {copied ? <span className="flex items-center gap-1"><Check className="w-4 h-4" /> Copied!</span> : 'Copy'}
                    </button>
                </div>
            </div>
            <div className="bg-[var(--bg-elevated)] rounded-xl p-6 border border-[var(--border-active)] max-h-96 overflow-y-auto">
                <pre className="whitespace-pre-wrap text-sm text-secondary font-sans leading-relaxed">
                    {coverLetter}
                </pre>
            </div>
        </div>
    );
};

export default CoverLetterPreview;
