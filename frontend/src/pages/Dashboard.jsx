import { useState, useEffect } from 'react';
import { getStreak, saveResumeRating } from '../api/dashboard';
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
    const [streak, setStreak] = useState({ days: 0, isActive: false });

    const userName = localStorage.getItem('userName') || 'User';
    const freeAccess = useAppStore((state) => state.freeAccess);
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

    // The page renders immediately; each card loads its own data
    useEffect(() => {
        getStreak().then(setStreak).catch(() => {
            // non-fatal: the streak card keeps its default
        });
    }, []);

    return (
        <ErrorBoundary>
        <div className="min-h-screen bg-[var(--bg-primary)]">
            <div className="w-full max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-3">

                {/* Row 1: Welcome Hero + Credits + Streak */}
                <div className={`grid grid-cols-1 gap-3 ${freeAccess ? "md:grid-cols-[3fr_1fr]" : "md:grid-cols-[2.5fr_1fr_1fr]"}`} style={{ animation: 'fadeSlideIn 0.5s ease-out forwards', opacity: 0 }}>
                    <WelcomeHero userName={userName} plan={subscriptionTier} billingCycle={billingCycle} showPlan={!freeAccess} />
                    {!freeAccess && <CreditCard balance={credits} />}
                    <StreakCard
                        days={streak.days}
                        isActive={streak.isActive}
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
