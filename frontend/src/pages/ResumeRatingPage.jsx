import React from 'react';
import ResumeRating from '../components/ResumeRating';

/**
 * Resume Rating Page
 * This page allows users to upload their resume and get a comprehensive
 * rating based on current job market standards
 */
const ResumeRatingPage = () => {
    return (
        <div className="min-h-screen bg-surface relative overflow-hidden">
            {/* Background orbs */}
            <div className="orb-warm w-[400px] h-[400px] top-[-5%] right-[-5%] opacity-20 fixed" />
            <div className="orb-blue w-[300px] h-[300px] bottom-[20%] left-[-5%] opacity-15 fixed" />

            {/* Resume Rating Component */}
            <div className="relative z-10 page-transition">
                <ResumeRating />
            </div>
        </div>
    );
};

export default ResumeRatingPage;
