import supabase from '../config/supabaseClient';
import React from 'react';
import DemoSection from '../components/DemoSection';
import Logo from '../components/Logo';

/**
 * Dedicated Demo Page - shows only the demo section
 * Accessible after user signs in
 */
const DemoPage = () => {
    console.log(supabase);

    return (
        <div className="min-h-screen bg-surface relative overflow-hidden">
            {/* Background orbs */}
            <div className="orb-warm w-[400px] h-[400px] top-[-5%] right-[-5%] opacity-20 fixed" />
            <div className="orb-blue w-[300px] h-[300px] bottom-[20%] left-[-5%] opacity-15 fixed" />

            {/* Header */}
            <div className="bg-[var(--bg-secondary)]/80 backdrop-blur-md border-b border-borderLight py-4 px-4 sticky top-0 z-10">
                <div className="max-w-7xl mx-auto flex items-center justify-between">
                    <div>
                        <Logo />
                        <p className="text-sm text-muted mt-1">Enhance your resume for any job</p>
                    </div>
                    <div className="flex items-center gap-4">
                        <span className="text-sm text-secondary">
                            {localStorage.getItem('userEmail') || 'User'}
                        </span>
                        <button
                            onClick={() => {
                                localStorage.removeItem('authToken');
                                localStorage.removeItem('userEmail');
                                window.location.href = '/';
                            }}
                            className="px-4 py-2 rounded-lg border border-[var(--border-subtle)] text-secondary hover:bg-[var(--bg-elevated)] hover:border-[var(--border-active)] hover:text-[var(--accent-primary)] transition-all font-medium text-sm"
                        >
                            Sign Out
                        </button>
                    </div>
                </div>
            </div>

            {/* Demo Section */}
            <DemoSection />
        </div>
    );
};

export default DemoPage;