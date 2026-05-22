import React, { useState, useEffect, useCallback } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, Outlet } from 'react-router-dom';
import Hero from './components/Hero';
import Differentiators from './components/Differentiators';
import Pricing from './components/Pricing';
import Navbar from './components/Navbar';
import InsufficientCreditsModal from './components/InsufficientCreditsModal';
import Dashboard from './pages/Dashboard';
import PricingPage from './pages/PricingPage';
import TailorResumePage from './pages/TailorResumePage';
import JobsForYouPage from './pages/JobsForYouPage';
import ResumeRatingPage from './pages/ResumeRatingPage';
import EnhanceResumePage from './pages/EnhanceResumePage';
import ResumeBuilderPage from './pages/ResumeBuilderPage';
import EvaluationDetailPage from './pages/EvaluationDetailPage';
import PipelinePage from './pages/PipelinePage';
import StoryBankPage from './pages/StoryBankPage';
import InterviewPrepPage from './pages/InterviewPrepPage';
import InsightsPage from './pages/InsightsPage';
import ScannerSettingsPage from './pages/ScannerSettingsPage';
import LoginPage from './pages/LoginPage';
import ContactPage from './pages/ContactPage';
import Logo from './components/Logo';
import { refreshAuthState } from './lib/authSession';

const HomePage = () => {
    return (
        <div className="min-h-screen page-transition" style={{ background: '#ffffff' }}>
            {/* Sky section: dark blue brush at top, linear sky gradient down to bright white */}
            <div style={{
                background: 'radial-gradient(ellipse 100% 200px at 50% 0%, rgba(15, 32, 64, 0.12) 0%, transparent 100%), linear-gradient(180deg, #a8d4f0 0%, #c8e8f8 8%, #dff0fb 25%, #f2f9fe 50%, #fafdff 75%, #ffffff 100%)'
            }}>
                <Hero />
            </div>
            <Differentiators />
            <Pricing />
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
    const authToken = localStorage.getItem('authToken');
    if (!authToken) {
        return <Navigate to="/login" replace />;
    }
    return children;
};

// Authenticated layout with navbar
const AuthenticatedLayout = () => {
    return (
        <div className="min-h-screen" style={{ backgroundColor: 'var(--bg-primary)' }}>
            <Navbar />
            <main className="page-transition pb-16 md:pb-0">
                <Outlet />
            </main>
        </div>
    );
};

const App = () => {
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
                isOpen={creditModal.open}
                onClose={() => setCreditModal((prev) => ({ ...prev, open: false }))}
                required={creditModal.required}
                available={creditModal.available}
                feature={creditModal.feature}
            />
            <Router>
                <Routes>
                    <Route path="/" element={<HomePage />} />
                    <Route path="/login" element={<LoginPage />} />
                    <Route path="/pricing" element={<PricingPage />} />
                    <Route path="/contact" element={<ContactPage />} />
                    {/* Legacy route - redirect to new tailor-resume page */}
                    <Route
                        path="/demo"
                        element={
                            <ProtectedRoute>
                                <Navigate to="/tailor-resume" replace />
                            </ProtectedRoute>
                        }
                    />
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
            </Router>
        </>
    );
};

export default App;
