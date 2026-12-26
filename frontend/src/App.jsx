import React, { Suspense, lazy, useState, useEffect, useCallback } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, Outlet, useLocation } from 'react-router-dom';
import Hero from './components/Hero';
import Differentiators from './components/Differentiators';
import Pricing from './components/Pricing';
import Navbar from './components/Navbar';
import ErrorBoundary from './components/ErrorBoundary';
import InsufficientCreditsModal from './components/InsufficientCreditsModal';
import Logo from './components/Logo';
import client from './api/client';
import { useAppStore } from './store/useAppStore';
import { refreshAuthState } from './lib/authSession';

// Each page is its own chunk, so a visit only downloads the page it opens
const DemoPage = lazy(() => import('./pages/DemoPage'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const PricingPage = lazy(() => import('./pages/PricingPage'));
const TailorResumePage = lazy(() => import('./pages/TailorResumePage'));
const JobsForYouPage = lazy(() => import('./pages/JobsForYouPage'));
const ResumeRatingPage = lazy(() => import('./pages/ResumeRatingPage'));
const EnhanceResumePage = lazy(() => import('./pages/EnhanceResumePage'));
const ResumeBuilderPage = lazy(() => import('./pages/ResumeBuilderPage'));
const EvaluationDetailPage = lazy(() => import('./pages/EvaluationDetailPage'));
const PipelinePage = lazy(() => import('./pages/PipelinePage'));
const StoryBankPage = lazy(() => import('./pages/StoryBankPage'));
const InterviewPrepPage = lazy(() => import('./pages/InterviewPrepPage'));
const InsightsPage = lazy(() => import('./pages/InsightsPage'));
const ScannerSettingsPage = lazy(() => import('./pages/ScannerSettingsPage'));
const LoginPage = lazy(() => import('./pages/LoginPage'));
const ContactPage = lazy(() => import('./pages/ContactPage'));

const PageLoader = () => (
    <div className="flex items-center justify-center py-20">
        <div className="w-8 h-8 border-2 border-[var(--border-subtle)] border-t-[var(--accent-primary)] rounded-full animate-spin" />
    </div>
);

const HomePage = () => {
    const freeAccess = useAppStore((state) => state.freeAccess);
    return (
        <div className="min-h-screen page-transition" style={{ background: '#ffffff' }}>
            {/* Sky section: dark blue brush at top, linear sky gradient down to bright white */}
            <div style={{
                background: 'radial-gradient(ellipse 100% 200px at 50% 0%, rgba(15, 32, 64, 0.12) 0%, transparent 100%), linear-gradient(180deg, #a8d4f0 0%, #c8e8f8 8%, #dff0fb 25%, #f2f9fe 50%, #fafdff 75%, #ffffff 100%)'
            }}>
                <Hero />
            </div>
            <Differentiators />
            {!freeAccess && <Pricing />}
            <footer style={{ backgroundColor: '#1a2d47' }} className="py-12 px-6">
                <div className="max-w-6xl mx-auto">
                    <div className="flex flex-col md:flex-row items-center justify-between gap-6">
                        <Logo white />
                        <div className="flex items-center gap-6">
                            <a href="#" className="text-sm transition-colors" style={{ color: 'rgba(255,255,255,0.6)' }} onMouseEnter={e => e.target.style.color = '#ffffff'} onMouseLeave={e => e.target.style.color = 'rgba(255,255,255,0.6)'}>About</a>
                            <a href="#" className="text-sm transition-colors" style={{ color: 'rgba(255,255,255,0.6)' }} onMouseEnter={e => e.target.style.color = '#ffffff'} onMouseLeave={e => e.target.style.color = 'rgba(255,255,255,0.6)'}>Privacy</a>
                            <a href="#" className="text-sm transition-colors" style={{ color: 'rgba(255,255,255,0.6)' }} onMouseEnter={e => e.target.style.color = '#ffffff'} onMouseLeave={e => e.target.style.color = 'rgba(255,255,255,0.6)'}>Terms</a>
                            <a href="/contact" className="text-sm transition-colors" style={{ color: 'rgba(255,255,255,0.6)' }} onMouseEnter={e => e.target.style.color = '#ffffff'} onMouseLeave={e => e.target.style.color = 'rgba(255,255,255,0.6)'}>Contact</a>
                        </div>
                    </div>
                    <div className="mt-8 pt-6" style={{ borderTop: '1px solid rgba(255,255,255,0.1)' }}>
                        <p className="text-center text-sm" style={{ color: 'rgba(255,255,255,0.4)' }}>
                            © 2026 Uplyft. Built to win interviews.
                        </p>
                    </div>
                </div>
            </footer>
        </div>
    );
};

const ProtectedRoute = ({ children }) => {
    const location = useLocation();
    if (!localStorage.getItem('authToken')) {
        const returnTo = encodeURIComponent(location.pathname + location.search);
        return <Navigate to={`/login?return_to=${returnTo}`} replace />;
    }
    return children;
};

// Authenticated layout with navbar
const AuthenticatedLayout = () => {
    return (
        <div className="min-h-screen" style={{ backgroundColor: 'var(--bg-primary)' }}>
            <Navbar />
            <main className="page-transition pb-16 md:pb-0">
                <Suspense fallback={<PageLoader />}>
                    <Outlet />
                </Suspense>
            </main>
        </div>
    );
};

const App = () => {
    const freeAccess = useAppStore((state) => state.freeAccess);
    const accessLoaded = useAppStore((state) => state.accessLoaded);

    useEffect(() => {
        function refreshAccess() {
            client.get('/api/access').then(({ data }) => {
                if (typeof data.free_access === 'boolean') {
                    useAppStore.getState().setFreeAccess(data.free_access);
                } else {
                    useAppStore.getState().setFreeAccess(useAppStore.getState().freeAccess);
                }
            }).catch(() => {
                useAppStore.getState().setFreeAccess(useAppStore.getState().freeAccess);
            });
        }
        refreshAccess();
        window.addEventListener('focus', refreshAccess);
        return () => window.removeEventListener('focus', refreshAccess);
    }, []);

    const [creditModal, setCreditModal] = useState({ open: false, required: 0, available: 0, feature: '' });

    const handleInsufficientCredits = useCallback((e) => {
        const { required, available, feature } = e.detail;
        setCreditModal({ open: true, required, available, feature });
    }, []);

    useEffect(() => {
        window.addEventListener('insufficient-credits', handleInsufficientCredits);
        return () => window.removeEventListener('insufficient-credits', handleInsufficientCredits);
    }, [handleInsufficientCredits]);

    useEffect(() => {
        const refreshIfAuthenticated = () => {
            if (!localStorage.getItem('authToken')) {
                return;
            }
            refreshAuthState().catch(() => {});
        };

        refreshAuthState().catch(() => {});

        const handleFocus = () => refreshIfAuthenticated();
        const handleVisibilityChange = () => {
            if (document.visibilityState === 'visible') {
                refreshIfAuthenticated();
            }
        };

        window.addEventListener('focus', handleFocus);
        document.addEventListener('visibilitychange', handleVisibilityChange);

        return () => {
            window.removeEventListener('focus', handleFocus);
            document.removeEventListener('visibilitychange', handleVisibilityChange);
        };
    }, []);

    return (
        <>
            <InsufficientCreditsModal
                isOpen={!freeAccess && creditModal.open}
                onClose={() => setCreditModal((prev) => ({ ...prev, open: false }))}
                required={creditModal.required}
                available={creditModal.available}
                feature={creditModal.feature}
            />
            <Router>
                <ErrorBoundary>
                <Suspense fallback={<PageLoader />}>
                    <Routes>
                        <Route path="/" element={<HomePage />} />
                        <Route path="/login" element={<LoginPage />} />
                        <Route path="/pricing" element={
                            !accessLoaded ? <PageLoader /> : freeAccess ? <Navigate to="/" replace /> : <PricingPage />
                        } />
                        <Route path="/contact" element={<ContactPage />} />
                        <Route path="/demo" element={<DemoPage />} />
                        {/* Jobs For You — standalone public route (has its own layout) */}
                        <Route path="/jobs-for-you" element={<JobsForYouPage />} />

                        {/* Authenticated routes with navbar */}
                        <Route
                            element={
                                <ProtectedRoute>
                                    <AuthenticatedLayout />
                                </ProtectedRoute>
                            }
                        >
                            <Route path="/dashboard" element={<Dashboard />} />
                            <Route path="/tailor-resume" element={<TailorResumePage />} />
                            <Route path="/resume-rating" element={<ResumeRatingPage />} />
                            <Route path="/enhance-resume" element={<EnhanceResumePage />} />
                            <Route path="/resume-builder" element={<ResumeBuilderPage />} />
                            <Route path="/evaluate/:id" element={<EvaluationDetailPage />} />
                            <Route path="/pipeline" element={<PipelinePage />} />
                            <Route path="/stories" element={<StoryBankPage />} />
                            <Route path="/interview-prep/:company" element={<InterviewPrepPage />} />
                            <Route path="/insights" element={<InsightsPage />} />
                            <Route path="/scanner-settings" element={<ScannerSettingsPage />} />
                        </Route>
                    </Routes>
                </Suspense>
                </ErrorBoundary>
            </Router>
        </>
    );
};

export default App;
