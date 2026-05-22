import React from 'react';
import ResumeBuilder from '../components/ResumeBuilder';

/**
 * Resume Builder Page
 * Canva-style resume editor with template selection, live preview, and PDF export
 */
const ResumeBuilderPage = () => {
    return (
        <div className="min-h-screen bg-[var(--bg-secondary)] page-transition">
            <ResumeBuilder />
        </div>
    );
};

export default ResumeBuilderPage;
