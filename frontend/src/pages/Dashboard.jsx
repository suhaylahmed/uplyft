import { useState, useEffect } from 'react';
import { getDashboardSummary, saveResumeRating } from '../api/dashboard';
import {
    WelcomeHero,
    CreditCard,
    StreakCard,
    QuickActions,
    ResumeAnalytics,
    TopJobMatches,
    GeneratedResumes,
} from '../components/dashboard';
import { useAppStore } from '../store/useAppStore';
import ErrorBoundary from '../components/ErrorBoundary';

const Dashboard = () => {
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState(null);
    const [dashboardData, setDashboardData] = useState({
        streak: { days: 0, isActive: false },
    });


    const userName = localStorage.getItem('userName') || 'User';
    const credits = useAppStore((state) => state.credits?.balance ?? 0);
    const subscriptionTier = useAppStore((state) => state.auth?.subscriptionTier || 'free');
    const billingCycle = useAppStore((state) => state.auth?.billingCycle || null);

    // Get rating results from Zustand store (current session)
    const ratingResults = useAppStore((state) => state.resumeRating?.results ?? null);

    // When a new rating is produced in this session, persist it to the backend
    useEffect(() => {
        if (ratingResults?.overallScore) {
            saveResumeRating({
                overallScore: ratingResults.overallScore,
                atsScore: ratingResults.atsScore,
                contentScore: ratingResults.contentScore,
                skillsScore: ratingResults.skillsScore,
                categoryRatings: ratingResults.categoryRatings || {},
            }).catch(() => {
                // non-fatal: backend save failed, component will still show store data
            });
        }
    }, [ratingResults]);

    useEffect(() => {
        fetchData();
    }, []);

    const fetchData = async () => {
        try {
            setIsLoading(true);
            const [summaryData] = await Promise.all([
                getDashboardSummary().catch(() => ({})),
            ]);

            setDashboardData({
                streak: summaryData.streak || { days: 0, isActive: false },
            });
        } catch (err) {
            console.error('Failed to fetch dashboard data:', err);
            setError('Failed to load dashboard data');
        } finally {
            setIsLoading(false);
        }
    };

    if (isLoading) {
        return (
            <div className="min-h-screen bg-[var(--bg-primary)]">
                <div className="w-full max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
                    <div className="flex items-center justify-center py-20">
                        <div className="w-8 h-8 border-2 border-[var(--border-subtle)] border-t-[var(--accent-primary)] rounded-full animate-spin" />
                    </div>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="min-h-screen bg-[var(--bg-primary)]">
                <div className="w-full max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
                    <div className="bg-red-50 border border-red-200 rounded-lg p-6 text-center">
                        <p className="text-red-600">{error}</p>
                        <button
                            onClick={fetchData}
                            className="mt-4 px-4 py-2 text-sm font-medium text-red-700 hover:text-red-800 transition-colors"
                        >
                            Retry
                        </button>
                    </div>
                </div>
            </div>
        );
    }

    return (
        <ErrorBoundary>
        <div className="min-h-screen bg-[var(--bg-primary)]">
            <div className="w-full max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-3">

                {/* Row 1: Welcome Hero + Credits + Streak */}
                <div className="grid grid-cols-1 md:grid-cols-[2.5fr_1fr_1fr] gap-3" style={{ animation: 'fadeSlideIn 0.5s ease-out forwards', opacity: 0 }}>
                    <WelcomeHero userName={userName} plan={subscriptionTier} billingCycle={billingCycle} />
                    <CreditCard balance={credits} />
                    <StreakCard
                        days={dashboardData.streak.days}
                        isActive={dashboardData.streak.isActive}
                    />
                </div>

                {/* Row 2: Quick Actions */}
                <div style={{ animation: 'fadeSlideIn 0.5s ease-out forwards', animationDelay: '80ms', opacity: 0 }}>
                    <QuickActions />
                </div>

                {/* Row 3: Resume Analytics + Top Job Matches (50/50) */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 md:h-[360px]" style={{ animation: 'fadeSlideIn 0.5s ease-out forwards', animationDelay: '160ms', opacity: 0 }}>
                    <ResumeAnalytics
                        ratingResults={ratingResults}
                    />
                    <TopJobMatches />
                </div>

                {/* Row 4: Generated Resumes */}
                <div style={{ animation: 'fadeSlideIn 0.5s ease-out forwards', animationDelay: '240ms', opacity: 0 }}>
                    <GeneratedResumes />
                </div>
            </div>
        </div>
        </ErrorBoundary>
    );
};

export default Dashboard;
