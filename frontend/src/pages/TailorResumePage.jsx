import React from 'react';
import { useLocation } from 'react-router-dom';
import DemoSection from '../components/DemoSection';
import { useAppStore } from '../store/useAppStore';

/**
 * Tailor Resume to Job Description Page
 * This is the main app page where users can upload their resume
 * and get it tailored to a specific job description
 */
const TailorResumePage = () => {
    const location = useLocation();
    const { resumeFile, jobDescription } = location.state || {};
    const auth = useAppStore((state) => state.auth);
    const freeAccess = useAppStore((state) => state.freeAccess);
    const isTailorLocked = !freeAccess && !auth.paidAccess;
    const lockMessage = auth.planExpiresAt
        ? 'Your plan has expired. Upgrade to access Tailor.'
        : 'Upgrade to access Tailor.';

    return (
        <div className="min-h-screen bg-[var(--bg-secondary)]">
            <div className="w-full px-4 sm:px-6 lg:px-8 xl:px-12 py-8 lg:py-12 page-transition">
                <DemoSection 
                    initialResumeFile={resumeFile}
                    initialJobText={jobDescription}
                    isLocked={isTailorLocked}
                    lockMessage={lockMessage}
                />
            </div>
        </div>
    );
};

export default TailorResumePage;
