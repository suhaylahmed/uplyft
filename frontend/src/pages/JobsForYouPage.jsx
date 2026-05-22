import React from 'react';
import { NavLink } from 'react-router-dom';
import JobsForYou from '../components/JobsForYou';
import Navbar from '../components/Navbar';
import Logo from '../components/Logo';

/**
 * Lightweight header for unauthenticated users visiting /jobs-for-you directly.
 * Matches the Navbar's visual style (glassmorphism, height, spacing).
 */
const StandaloneHeader = () => (
    <nav className="bg-[var(--bg-secondary)]/80 backdrop-blur-md border-b border-[var(--border-subtle)] sticky top-0 z-50">
        <div className="w-full mx-auto px-6 sm:px-8 lg:px-12 xl:px-16">
            <div className="flex items-center justify-between h-20">
                <div className="flex-shrink-0 flex items-center">
                    <Logo />
                </div>

                <div className="flex items-center gap-2">
                    <NavLink
                        to="/"
                        className="flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-elevated)] transition-all duration-300"
                    >
                        <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
                        </svg>
                        Home
                    </NavLink>
                    <NavLink
                        to="/login"
                        className="flex items-center gap-2 px-5 py-2.5 rounded-full text-sm font-medium text-white btn-primary"
                    >
                        Sign In
                    </NavLink>
                </div>
            </div>
        </div>
    </nav>
);

/**
 * Standalone Jobs For You page.
 * Works independently — users can upload their resume and find matching jobs
 * without needing to be authenticated or use other features first.
 */
export default function JobsForYouPage() {
    const isAuthenticated = !!localStorage.getItem('authToken');

    return (
        <div className="min-h-screen bg-white">
            {isAuthenticated ? <Navbar /> : <StandaloneHeader />}
            <main className="page-transition">
                <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                    <JobsForYou />
                </div>
            </main>
        </div>
    );
}
