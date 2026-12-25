import React from 'react';
import { NavLink } from 'react-router-dom';
import { TrendingUp } from 'lucide-react';
import { clearAllSessionStorage } from '../hooks/usePersistentFile';
import { useAppStore } from '../store/useAppStore';
import { clearStoredAuth } from '../lib/authSession';
import Logo from './Logo';
import CreditBadge from './CreditBadge';

/**
 * Navigation bar for authenticated users
 * Shows Dashboard and Tailor Resume links
 */
const Navbar = () => {
    const freeAccess = useAppStore((state) => state.freeAccess);
    const auth = useAppStore((state) => state.auth);
    const userEmail = auth.email || localStorage.getItem('userEmail') || 'User';
    const userName = auth.name || localStorage.getItem('userName') || userEmail;
    const userPicture = auth.picture || localStorage.getItem('userPicture');
    const clearAllData = useAppStore((state) => state.clearAllData);

    const handleSignOut = () => {
        clearStoredAuth();
        // Clear all session storage (persistent data) on logout
        clearAllSessionStorage();
        // Clear Zustand store persisted data
        clearAllData();
        window.location.href = '/';
    };

    const navItems = [
        {
            path: '/dashboard',
            label: 'Dashboard',
            shortLabel: 'Home',
            icon: (
                <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
                </svg>
            ),
        },
        {
            path: '/resume-rating',
            label: 'Rate Resume',
            shortLabel: 'Rate',
            icon: (
                <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z" />
                </svg>
            ),
        },
        {
            path: '/enhance-resume',
            label: 'Enhance',
            shortLabel: 'Enhance',
            icon: (
                <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
            ),
        },
        {
            path: '/jobs-for-you',
            label: 'Job Matches',
            shortLabel: 'Jobs',
            icon: (
                <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                </svg>
            ),
        },
        {
            path: '/tailor-resume',
            label: 'Tailor Resume',
            shortLabel: 'Tailor',
            icon: (
                <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
            ),
        },
        {
            path: '/resume-builder',
            label: 'Resume Builder',
            shortLabel: 'Builder',
            icon: (
                <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                </svg>
            ),
        },
    ];

    return (
        <>
        <nav className="border-b sticky top-0 z-50" style={{ backgroundColor: 'rgba(255,255,255,0.65)', backdropFilter: 'blur(16px)', WebkitBackdropFilter: 'blur(16px)', borderColor: 'rgba(104,176,234,0.2)' }}>
            <div className="w-full mx-auto px-6 sm:px-8 lg:px-12">
                <div className="hidden md:flex items-center h-16 relative">
                    {/* Logo */}
                    <div className="flex-shrink-0">
                        <Logo />
                    </div>

                    {/* Navigation Links - pinned to true page center */}
                    <div className="absolute left-1/2 -translate-x-1/2 flex items-center gap-0.5">
                        {navItems.map((item) => (
                            <NavLink
                                key={item.path}
                                to={item.path}
                                className={({ isActive }) =>
                                    `flex items-center gap-1.5 px-2.5 py-1.5 rounded-full text-xs font-medium transition-all duration-200 whitespace-nowrap border ${isActive ? 'border-[rgba(74,147,219,0.2)]' : 'border-transparent'}`
                                }
                                style={({ isActive }) => ({
                                    color: isActive ? 'var(--text-primary)' : 'var(--text-muted)',
                                    backgroundColor: isActive ? '#ffffff' : 'transparent',
                                })}
                            >
                                <span className="[&>svg]:h-4 [&>svg]:w-4 [&>svg]:flex-shrink-0">{item.icon}</span>
                                <span className="hidden lg:block">{item.label}</span>
                            </NavLink>
                        ))}
                    </div>

                    {/* Right side: Upgrade + Profile */}
                    <div className="ml-auto flex-shrink-0 flex items-center gap-1.5">
                        {!freeAccess && <NavLink
                            to="/pricing"
                            className="nav-plans-btn flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium transition-all duration-200 whitespace-nowrap border"
                        >
                            <TrendingUp className="h-3.5 w-3.5" />
                            <span>Upgrade</span>
                        </NavLink>}
                        <div className="flex items-center gap-1.5 px-1.5 py-1 rounded-full border" style={{ borderColor: 'rgba(104,176,234,0.2)', backgroundColor: 'rgba(255,255,255,0.5)' }}>
                            {!freeAccess && <CreditBadge />}
                            {userPicture ? (
                                <img
                                    src={userPicture}
                                    alt="User Profile"
                                    className="w-7 h-7 rounded-full border object-cover"
                                    style={{ borderColor: 'var(--border-subtle)' }}
                                />
                            ) : (
                                <div
                                    className="w-7 h-7 rounded-full flex items-center justify-center font-medium border text-xs"
                                    style={{ backgroundColor: 'var(--bg-elevated)', color: 'var(--text-secondary)', borderColor: 'var(--border-subtle)' }}
                                >
                                    {userName.charAt(0).toUpperCase()}
                                </div>
                            )}
                            <button
                                onClick={handleSignOut}
                                className="logout-btn p-1 rounded-full border transition-all flex items-center justify-center"
                                style={{ borderColor: 'rgba(104,176,234,0.2)', color: 'var(--text-muted)', backgroundColor: 'transparent' }}
                                title="Sign Out"
                            >
                                <svg xmlns="http://www.w3.org/2000/svg" className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                                </svg>
                            </button>
                        </div>
                    </div>
                </div>

                {/* Mobile top bar */}
                <div className="md:hidden flex items-center justify-between h-12">
                    <Logo />
                    <div className="flex items-center gap-2">
                        {!freeAccess && <CreditBadge />}
                        {userPicture ? (
                            <img
                                src={userPicture}
                                alt="User Profile"
                                className="w-7 h-7 rounded-full border object-cover"
                                style={{ borderColor: 'var(--border-subtle)' }}
                            />
                        ) : (
                            <div
                                className="w-7 h-7 rounded-full flex items-center justify-center font-medium border text-xs"
                                style={{ backgroundColor: 'var(--bg-elevated)', color: 'var(--text-secondary)', borderColor: 'var(--border-subtle)' }}
                            >
                                {userName.charAt(0).toUpperCase()}
                            </div>
                        )}
                        <button
                            onClick={handleSignOut}
                            className="p-1.5 rounded-full border transition-all flex items-center justify-center"
                            style={{ borderColor: 'rgba(104,176,234,0.2)', color: 'var(--text-muted)', backgroundColor: 'transparent' }}
                            title="Sign Out"
                        >
                            <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                            </svg>
                        </button>
                    </div>
                </div>
            </div>
        </nav>

        {/* Floating Upgrade button — mobile only */}
        {!freeAccess && <NavLink
            to="/pricing"
            className="md:hidden fixed z-40"
            style={{ top: '60px', right: '12px' }}
        >
            <div style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
                padding: '5px 10px 5px 7px',
                borderRadius: '999px',
                background: 'linear-gradient(to top, #78bcf2, #4a93db)',
                border: '1.5px solid rgba(120,188,242,0.5)',
                color: 'white',
                fontSize: '11px',
                fontWeight: 600,
                whiteSpace: 'nowrap',
                boxShadow: '0 2px 8px rgba(74,147,219,0.35)',
            }}>
                <TrendingUp style={{ width: '12px', height: '12px', flexShrink: 0 }} />
                <span>Upgrade</span>
            </div>
        </NavLink>}

        {/* Fixed bottom nav — mobile only */}
        <nav
            className="md:hidden fixed bottom-0 left-0 right-0 z-50 border-t"
            style={{ backgroundColor: 'rgba(255,255,255,0.95)', backdropFilter: 'blur(16px)', WebkitBackdropFilter: 'blur(16px)', borderColor: 'rgba(104,176,234,0.2)', paddingBottom: 'env(safe-area-inset-bottom)' }}
        >
            <div className="grid grid-cols-6 w-full">
                {navItems.map((item) => (
                    <NavLink
                        key={item.path}
                        to={item.path}
                        className={({ isActive }) =>
                            `flex flex-col items-center justify-center gap-0.5 py-2.5 text-[10px] font-medium transition-colors border-t-2 ${isActive ? 'border-[var(--accent-primary)]' : 'border-transparent'}`
                        }
                        style={({ isActive }) => ({
                            color: isActive ? 'var(--accent-primary)' : 'var(--text-muted)',
                        })}
                    >
                        <span className="[&>svg]:h-5 [&>svg]:w-5">{item.icon}</span>
                        <span>{item.shortLabel}</span>
                    </NavLink>
                ))}
            </div>
        </nav>
        </>
    );
};

export default Navbar;
