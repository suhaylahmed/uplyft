import React from 'react';
import { useLocation } from 'react-router-dom';
import EnhanceResume from '../components/EnhanceResume';

/**
 * Enhance Resume Page
 * Dedicated page for the resume enhancement feature
 * Allows users to upload their resume and get AI-powered improvements
 */
const EnhanceResumePage = () => {
    const location = useLocation();
    const { resumeFile } = location.state || {};

    return (
        <div className="min-h-screen bg-surface relative overflow-hidden">
            {/* Background orbs */}
            <div className="orb-warm w-[400px] h-[400px] top-[-5%] right-[-5%] opacity-20 fixed" />
            <div className="orb-blue w-[300px] h-[300px] bottom-[20%] left-[-5%] opacity-15 fixed" />

            {/* Enhance Resume Component */}
            <div className="relative z-10 page-transition">
                <EnhanceResume 
                    initialResumeFile={resumeFile}
                />
            </div>
        </div>
    );
};

export default EnhanceResumePage;