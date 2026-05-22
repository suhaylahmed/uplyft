# Dashboard Revamp — Career Command Center Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the current flat dashboard with a dense bento-box layout featuring welcome hero, credits/streak cards, quick actions, resume analytics with score/history toggle, skill gap pills, top job matches, recent activity, and generated resumes.

**Architecture:** All 7 new components + 2 modified existing components are pure frontend. No backend changes needed — all data sources already exist (API endpoints, localStorage, Zustand store). The main `Dashboard.jsx` page orchestrates data fetching and passes props to each bento cell.

**Tech Stack:** React, Tailwind CSS, Recharts (v3.7.0, already installed), react-router-dom (useNavigate), Zustand (useAppStore), date-fns (formatDistanceToNow, already installed)

**Spec:** `docs/superpowers/specs/2026-04-18-dashboard-revamp-design.md`

---

### Task 1: WelcomeHero Component

**Files:**
- Create: `frontend/src/components/dashboard/WelcomeHero.jsx`

- [ ] **Step 1: Create WelcomeHero.jsx**

```jsx
const WelcomeHero = ({ userName, overallScore }) => {
    const getMotivationalText = () => {
        if (overallScore === null || overallScore === undefined) {
            return "Here's an overview of your resume progress.";
        }
        if (overallScore >= 80) return 'Your resume is looking strong. Keep it up!';
        if (overallScore >= 50) return 'Good progress — a few tweaks could make a big difference.';
        return "Let's get your resume in shape. Start with a review!";
    };

    return (
        <div className="bg-gradient-to-br from-[#4a93db] to-[#2563b8] rounded-[14px] p-5 lg:p-6 text-white flex flex-col justify-center min-h-[120px]">
            <p className="text-[13px] text-white/70">Welcome back,</p>
            <h1 className="text-2xl font-bold mt-1">{userName || 'User'} 👋</h1>
            <p className="text-[11px] text-white/60 mt-2">{getMotivationalText()}</p>
        </div>
    );
};

export default WelcomeHero;
```

- [ ] **Step 2: Verify it doesn't break the build**

Run: `cd frontend && npx vite build --logLevel error 2>&1 | tail -5`
Expected: Build succeeds (this file isn't imported yet, so no impact)

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/dashboard/WelcomeHero.jsx
git commit -m "feat(dashboard): add WelcomeHero component

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 2: CreditCard and StreakCard Components

**Files:**
- Create: `frontend/src/components/dashboard/CreditCard.jsx`
- Create: `frontend/src/components/dashboard/StreakCard.jsx`

- [ ] **Step 1: Create CreditCard.jsx**

```jsx
const CreditCard = ({ balance }) => {
    return (
        <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-4 text-center flex flex-col justify-center min-h-[120px]">
            <p className="text-[10px] text-[#94a3b8] tracking-wide">CREDITS</p>
            <p className="text-[26px] font-bold text-[#4a93db] mt-1">{balance ?? 0}</p>
            <p className="text-[9px] text-[#94a3b8]">remaining</p>
        </div>
    );
};

export default CreditCard;
```

- [ ] **Step 2: Create StreakCard.jsx**

```jsx
const StreakCard = ({ days, isActive }) => {
    return (
        <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-4 text-center flex flex-col justify-center min-h-[120px]">
            <p className="text-[10px] text-[#94a3b8]">🔥 STREAK</p>
            <p className="text-[26px] font-bold text-[#f59e0b] mt-1">{days || 0}</p>
            <p className="text-[9px] text-[#94a3b8]">{isActive ? 'days active' : 'start today!'}</p>
        </div>
    );
};

export default StreakCard;
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/dashboard/CreditCard.jsx frontend/src/components/dashboard/StreakCard.jsx
git commit -m "feat(dashboard): add CreditCard and StreakCard components

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 3: QuickActions Component

**Files:**
- Create: `frontend/src/components/dashboard/QuickActions.jsx`

- [ ] **Step 1: Create QuickActions.jsx**

```jsx
import { useNavigate } from 'react-router-dom';

const actions = [
    { icon: '📊', label: 'Rate Resume', path: '/resume-rating' },
    { icon: '✨', label: 'Enhance', path: '/enhance-resume' },
    { icon: '🎯', label: 'Tailor to JD', path: '/tailor-resume' },
    { icon: '💼', label: 'Find Jobs', path: '/jobs-for-you' },
    { icon: '📝', label: 'Build Resume', path: '/resume-builder' },
];

const QuickActions = () => {
    const navigate = useNavigate();

    return (
        <div className="flex gap-2">
            {actions.map((action) => (
                <button
                    key={action.path}
                    onClick={() => navigate(action.path)}
                    className="flex-1 bg-white border border-[#e2e8f0] rounded-[10px] p-3 text-center text-[#475569] hover:border-[#4a93db] hover:bg-[#f0f7ff] transition-all cursor-pointer"
                >
                    <div className="text-base mb-1">{action.icon}</div>
                    <div className="text-[9px] font-medium">{action.label}</div>
                </button>
            ))}
        </div>
    );
};

export default QuickActions;
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/dashboard/QuickActions.jsx
git commit -m "feat(dashboard): add QuickActions strip component

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 4: ResumeAnalytics Component (Toggle: Scores / History)

**Files:**
- Create: `frontend/src/components/dashboard/ResumeAnalytics.jsx`

This is the most complex component — it has a toggle between Score Breakdown (horizontal bars) and Rating History (Recharts AreaChart).

- [ ] **Step 1: Create ResumeAnalytics.jsx**

```jsx
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
    AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts';

const CATEGORIES = [
    { key: 'ats', label: 'ATS Compatibility', color: '#4a93db' },
    { key: 'content', label: 'Content Quality', color: '#6366f1' },
    { key: 'skills', label: 'Skills Presentation', color: '#f59e0b' },
    { key: 'impact', label: 'Impact & Metrics', color: '#1a9e60' },
    { key: 'formatting', label: 'Formatting', color: '#8b5cf6' },
];

const getGrade = (score) => {
    if (score >= 95) return 'A+';
    if (score >= 90) return 'A';
    if (score >= 85) return 'A-';
    if (score >= 80) return 'B+';
    if (score >= 75) return 'B';
    if (score >= 70) return 'B-';
    if (score >= 65) return 'C+';
    if (score >= 60) return 'C';
    if (score >= 55) return 'C-';
    if (score >= 50) return 'D';
    return 'F';
};

const ResumeAnalytics = ({ ratingResults, ratingHistory }) => {
    const [view, setView] = useState('scores');
    const navigate = useNavigate();

    const scores = ratingResults ? {
        ats: ratingResults.atsScore ?? 0,
        content: ratingResults.contentScore ?? 0,
        skills: ratingResults.skillsScore ?? 0,
        impact: ratingResults.categoryRatings?.impact
            ?? Math.round(((ratingResults.overallScore ?? 0) + (ratingResults.atsScore ?? 0)) / 2),
        formatting: ratingResults.categoryRatings?.formatting
            ?? (ratingResults.contentScore ?? 0),
        overall: ratingResults.overallScore ?? 0,
    } : null;

    if (!scores && (!ratingHistory || ratingHistory.length === 0)) {
        return (
            <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-5 text-center">
                <p className="text-sm text-[#475569] mb-3">Rate your resume to see detailed analytics</p>
                <button
                    onClick={() => navigate('/resume-rating')}
                    className="px-4 py-2 text-sm font-medium text-white bg-[#4a93db] rounded-lg hover:bg-[#3a7fc0] transition-colors"
                >
                    Rate Resume →
                </button>
            </div>
        );
    }

    return (
        <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-5">
            <div className="flex justify-between items-center mb-4">
                <h2 className="text-[13px] font-semibold text-[#1e293b]">Resume Analytics</h2>
                <div className="flex bg-[#f1f5f9] rounded-lg overflow-hidden text-[10px]">
                    <button
                        onClick={() => setView('scores')}
                        className={`px-3.5 py-1.5 font-medium transition-colors ${
                            view === 'scores'
                                ? 'bg-[#4a93db] text-white'
                                : 'text-[#64748b] hover:text-[#475569]'
                        }`}
                    >
                        Scores
                    </button>
                    <button
                        onClick={() => setView('history')}
                        className={`px-3.5 py-1.5 font-medium transition-colors ${
                            view === 'history'
                                ? 'bg-[#4a93db] text-white'
                                : 'text-[#64748b] hover:text-[#475569]'
                        }`}
                    >
                        History
                    </button>
                </div>
            </div>

            {view === 'scores' && scores ? (
                <div>
                    {/* Overall Score Pill */}
                    <div className="flex items-center gap-3 mb-4 p-2.5 bg-[#f8fafc] rounded-[10px]">
                        <span className="text-[28px] font-bold text-[#1e293b]">{scores.overall}</span>
                        <div className="text-[10px] text-[#64748b] leading-snug">
                            Overall Score<br />
                            <span className="text-[#4a93db] font-semibold">{getGrade(scores.overall)} Grade</span>
                        </div>
                        <div className="ml-auto w-[120px] bg-[rgba(74,147,219,0.1)] rounded-lg h-1.5 overflow-hidden">
                            <div
                                className="h-full bg-[#4a93db] rounded-lg transition-all duration-700"
                                style={{ width: `${scores.overall}%` }}
                            />
                        </div>
                    </div>

                    {/* Category Bars */}
                    <div className="flex flex-col gap-3">
                        {CATEGORIES.map((cat) => (
                            <div key={cat.key} className="flex items-center gap-3">
                                <span className="text-[10px] text-[#64748b] w-[110px] shrink-0">{cat.label}</span>
                                <div className="flex-1 bg-[#f1f5f9] rounded-md h-2 overflow-hidden">
                                    <div
                                        className="h-full rounded-md transition-all duration-700"
                                        style={{ width: `${scores[cat.key]}%`, backgroundColor: cat.color }}
                                    />
                                </div>
                                <span className="text-[10px] font-semibold text-[#1e293b] w-7 text-right">
                                    {scores[cat.key]}
                                </span>
                            </div>
                        ))}
                    </div>
                </div>
            ) : view === 'history' ? (
                ratingHistory && ratingHistory.length > 0 ? (
                    <ResponsiveContainer width="100%" height={200}>
                        <AreaChart data={ratingHistory} margin={{ top: 5, right: 10, left: -20, bottom: 0 }}>
                            <defs>
                                <linearGradient id="scoreGradient" x1="0" y1="0" x2="0" y2="1">
                                    <stop offset="5%" stopColor="#4a93db" stopOpacity={0.3} />
                                    <stop offset="95%" stopColor="#4a93db" stopOpacity={0} />
                                </linearGradient>
                            </defs>
                            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                            <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#94a3b8' }} />
                            <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: '#94a3b8' }} />
                            <Tooltip
                                contentStyle={{ fontSize: 11, borderRadius: 8, border: '1px solid #e2e8f0' }}
                                formatter={(value) => [`${value}/100`, 'Score']}
                            />
                            <Area
                                type="monotone"
                                dataKey="score"
                                stroke="#4a93db"
                                strokeWidth={2}
                                fill="url(#scoreGradient)"
                            />
                        </AreaChart>
                    </ResponsiveContainer>
                ) : (
                    <div className="text-center py-8">
                        <p className="text-[10px] text-[#94a3b8]">Rate your resume multiple times to see your progress trend</p>
                    </div>
                )
            ) : (
                <div className="text-center py-8">
                    <p className="text-sm text-[#475569]">Rate your resume to see score breakdown</p>
                </div>
            )}
        </div>
    );
};

export default ResumeAnalytics;
```

- [ ] **Step 2: Verify build**

Run: `cd frontend && npx vite build --logLevel error 2>&1 | tail -5`
Expected: Build succeeds

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/dashboard/ResumeAnalytics.jsx
git commit -m "feat(dashboard): add ResumeAnalytics with Scores/History toggle

Score Breakdown shows horizontal bars for 5 categories.
Rating History shows Recharts AreaChart trend line.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 5: SkillGapPills Component

**Files:**
- Create: `frontend/src/components/dashboard/SkillGapPills.jsx`

- [ ] **Step 1: Create SkillGapPills.jsx**

```jsx
import { useNavigate } from 'react-router-dom';

const SkillGapPills = ({ ratingResults }) => {
    const navigate = useNavigate();

    const keywordsAnalysis = ratingResults?.keywordsAnalysis;
    const present = keywordsAnalysis?.present || [];
    const missing = keywordsAnalysis?.missing || [];

    if (present.length === 0 && missing.length === 0) {
        return (
            <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-4">
                <h2 className="text-xs font-semibold text-[#1e293b] mb-3">Skill Gap Analysis</h2>
                <p className="text-[10px] text-[#94a3b8] mb-3">Rate your resume to analyze skill gaps</p>
                <button
                    onClick={() => navigate('/resume-rating')}
                    className="text-[10px] font-medium text-[#4a93db] hover:text-[#3a7fc0] transition-colors"
                >
                    Rate Resume →
                </button>
            </div>
        );
    }

    const total = present.length + missing.length;
    const coverage = total > 0 ? Math.round((present.length / total) * 100) : 0;

    return (
        <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-4">
            <h2 className="text-xs font-semibold text-[#1e293b] mb-3">Skill Gap Analysis</h2>
            <div className="flex gap-1.5 flex-wrap">
                {present.map((skill) => (
                    <span
                        key={skill}
                        className="bg-[#dcfce7] text-[#166534] text-[9px] px-2.5 py-1 rounded-full"
                    >
                        ✓ {skill}
                    </span>
                ))}
                {missing.map((skill) => (
                    <span
                        key={skill}
                        className="bg-[#fee2e2] text-[#991b1b] text-[9px] px-2.5 py-1 rounded-full"
                    >
                        ✗ {skill}
                    </span>
                ))}
            </div>
            <div className="mt-2.5 flex gap-4 text-[9px] text-[#64748b]">
                <span>✓ {present.length} matched</span>
                <span>✗ {missing.length} gaps</span>
                <span className="text-[#4a93db] font-semibold">{coverage}% coverage</span>
            </div>
        </div>
    );
};

export default SkillGapPills;
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/dashboard/SkillGapPills.jsx
git commit -m "feat(dashboard): add SkillGapPills component

Keyword pills with matched/missing indicators and coverage %.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 6: TopJobMatches Component

**Files:**
- Create: `frontend/src/components/dashboard/TopJobMatches.jsx`

- [ ] **Step 1: Create TopJobMatches.jsx**

```jsx
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getSuitableJobs } from '../../api/dashboard';

const TopJobMatches = () => {
    const [jobs, setJobs] = useState([]);
    const [loading, setLoading] = useState(true);
    const navigate = useNavigate();

    useEffect(() => {
        const fetchJobs = async () => {
            try {
                const data = await getSuitableJobs(3);
                setJobs(data.jobs || []);
            } catch {
                // silently fail — empty state handles it
            } finally {
                setLoading(false);
            }
        };
        fetchJobs();
    }, []);

    const getMatchColor = (score) => {
        if (score >= 85) return 'text-[#1a9e60]';
        if (score >= 70) return 'text-[#f59e0b]';
        return 'text-[#94a3b8]';
    };

    if (loading) {
        return (
            <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-4">
                <h2 className="text-xs font-semibold text-[#1e293b] mb-3">Top Job Matches</h2>
                <div className="animate-pulse space-y-3">
                    {[1, 2, 3].map((i) => (
                        <div key={i} className="h-4 bg-[#f1f5f9] rounded" />
                    ))}
                </div>
            </div>
        );
    }

    if (jobs.length === 0) {
        return (
            <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-4">
                <h2 className="text-xs font-semibold text-[#1e293b] mb-3">Top Job Matches</h2>
                <p className="text-[10px] text-[#94a3b8] mb-3">Search for jobs to see top matches</p>
                <button
                    onClick={() => navigate('/jobs-for-you')}
                    className="text-[10px] font-medium text-[#4a93db] hover:text-[#3a7fc0] transition-colors"
                >
                    Find Jobs →
                </button>
            </div>
        );
    }

    return (
        <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-4">
            <h2 className="text-xs font-semibold text-[#1e293b] mb-3">Top Job Matches</h2>
            <div className="flex flex-col gap-2">
                {jobs.slice(0, 3).map((job, i) => (
                    <div key={job.id || i} className="flex justify-between text-[10px]">
                        <span className="text-[#475569] truncate mr-2">
                            🏢 <strong>{job.company}</strong> — {job.title}
                        </span>
                        {job.matchScore && (
                            <span className={`font-semibold shrink-0 ${getMatchColor(job.matchScore)}`}>
                                {job.matchScore}%
                            </span>
                        )}
                    </div>
                ))}
            </div>
        </div>
    );
};

export default TopJobMatches;
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/dashboard/TopJobMatches.jsx
git commit -m "feat(dashboard): add TopJobMatches component

Compact 3-row display with color-coded match scores.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 7: Simplify RecentActivityFeed for Bento Layout

**Files:**
- Modify: `frontend/src/components/dashboard/RecentActivityFeed.jsx`

The current component is 254 lines with streak counters, weekly goals, document lists, and encouragement banners. We need to simplify it to just show the 3 most recent activities with icons and timestamps — fitting the compact bento cell design.

- [ ] **Step 1: Rewrite RecentActivityFeed.jsx**

Replace the entire component with a simplified version that:
- Removes streak/weekly goal widgets (streak now lives in StreakCard)
- Removes document download buttons (moved to GeneratedResumes section)
- Shows only 3 recent activity items with emoji icons, title, and relative timestamp
- Accepts `activities` prop (array from dashboard API) and `documents` prop (array from user-documents API)
- Merges and sorts both arrays by timestamp, shows most recent 3

```jsx
import { formatDistanceToNow } from 'date-fns';

const ACTIVITY_ICONS = {
    resume_rated: { icon: '📊', bg: 'bg-[#eff6ff]' },
    resume_enhanced: { icon: '✨', bg: 'bg-[#f5f3ff]' },
    job_search: { icon: '💼', bg: 'bg-[#fefce8]' },
    resume_tailored: { icon: '🎯', bg: 'bg-[#f0fdf4]' },
    resume_built: { icon: '📝', bg: 'bg-[#fdf2f8]' },
    resume: { icon: '📄', bg: 'bg-[#eff6ff]' },
    review: { icon: '📊', bg: 'bg-[#eff6ff]' },
    application: { icon: '💼', bg: 'bg-[#fefce8]' },
};

const DEFAULT_ICON = { icon: '📋', bg: 'bg-[#f8fafc]' };

const formatTime = (timestamp) => {
    try {
        return formatDistanceToNow(new Date(timestamp), { addSuffix: true });
    } catch {
        return 'Recently';
    }
};

const RecentActivityFeed = ({ activities = [], documents = [] }) => {
    const docActivities = documents.map((doc) => ({
        id: doc.id,
        type: 'resume_tailored',
        title: doc.name || `Resume for ${doc.jobTarget || 'Job'}`,
        timestamp: doc.createdAt,
    }));

    const allActivities = [...activities, ...docActivities]
        .sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp))
        .slice(0, 3);

    if (allActivities.length === 0) {
        return (
            <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-4">
                <h2 className="text-xs font-semibold text-[#1e293b] mb-3">Recent Activity</h2>
                <p className="text-[9px] text-[#94a3b8]">Your activity will appear here as you use Uplyft</p>
            </div>
        );
    }

    return (
        <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-4">
            <h2 className="text-xs font-semibold text-[#1e293b] mb-3">Recent Activity</h2>
            <div className="flex flex-col gap-2.5 text-[9px] text-[#64748b]">
                {allActivities.map((activity, i) => {
                    const { icon, bg } = ACTIVITY_ICONS[activity.type] || DEFAULT_ICON;
                    return (
                        <div key={activity.id || i} className="flex gap-2 items-center">
                            <span className={`w-6 h-6 ${bg} rounded-md flex items-center justify-center text-xs shrink-0`}>
                                {icon}
                            </span>
                            <div className="min-w-0">
                                <div className="text-[#1e293b] truncate">{activity.title}</div>
                                <span>{formatTime(activity.timestamp)}</span>
                            </div>
                        </div>
                    );
                })}
            </div>
        </div>
    );
};

export default RecentActivityFeed;
```

- [ ] **Step 2: Verify build**

Run: `cd frontend && npx vite build --logLevel error 2>&1 | tail -5`
Expected: Build succeeds

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/dashboard/RecentActivityFeed.jsx
git commit -m "refactor(dashboard): simplify RecentActivityFeed for bento layout

Remove streak/weekly goal widgets, show only 3 recent activities
with emoji icons and relative timestamps.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 8: Adapt GeneratedResumes for Bento Layout

**Files:**
- Modify: `frontend/src/components/dashboard/GeneratedResumes.jsx`

The current component has a full-page layout with delete buttons and format dropdowns. We need to slim it down to show 2-3 recent resumes with compact View + Download pill buttons and a "View All →" link.

- [ ] **Step 1: Rewrite GeneratedResumes.jsx**

Replace with a compact bento-cell version:

```jsx
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getUserResumes, downloadSavedResume, downloadBlob } from '../../api/edit';

const GeneratedResumes = () => {
    const [resumes, setResumes] = useState([]);
    const [loading, setLoading] = useState(true);
    const navigate = useNavigate();

    useEffect(() => {
        const fetchResumes = async () => {
            try {
                const data = await getUserResumes();
                setResumes((data.resumes || []).slice(0, 3));
            } catch {
                // silently fail
            } finally {
                setLoading(false);
            }
        };
        fetchResumes();
    }, []);

    const handleDownload = async (resumeId, resumeName) => {
        try {
            const blob = await downloadSavedResume(resumeId, 'pdf');
            downloadBlob(blob, `${resumeName || 'resume'}.pdf`);
        } catch (err) {
            console.error('Download failed:', err);
        }
    };

    if (loading) {
        return (
            <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-4">
                <h2 className="text-xs font-semibold text-[#1e293b] mb-3">Generated Resumes</h2>
                <div className="animate-pulse space-y-2">
                    <div className="h-10 bg-[#f8fafc] rounded-lg" />
                    <div className="h-10 bg-[#f8fafc] rounded-lg" />
                </div>
            </div>
        );
    }

    if (resumes.length === 0) {
        return (
            <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-4">
                <h2 className="text-xs font-semibold text-[#1e293b] mb-3">Generated Resumes</h2>
                <p className="text-[10px] text-[#94a3b8]">Resumes you create will appear here</p>
            </div>
        );
    }

    const formatDate = (dateStr) => {
        try {
            return new Date(dateStr).toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
        } catch {
            return '';
        }
    };

    return (
        <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-4">
            <div className="flex justify-between items-center mb-3">
                <h2 className="text-xs font-semibold text-[#1e293b]">Generated Resumes</h2>
                <button
                    onClick={() => navigate('/resume-builder')}
                    className="text-[9px] text-[#4a93db] hover:text-[#3a7fc0] transition-colors"
                >
                    View All →
                </button>
            </div>
            <div className="flex flex-col gap-2">
                {resumes.map((resume) => (
                    <div
                        key={resume.id}
                        className="flex justify-between items-center p-2 bg-[#f8fafc] rounded-lg text-[10px]"
                    >
                        <div className="flex gap-2 items-center min-w-0">
                            <span className="text-sm shrink-0">📄</span>
                            <div className="min-w-0">
                                <div className="font-semibold text-[#1e293b] truncate">{resume.name}</div>
                                <span className="text-[8px] text-[#94a3b8]">
                                    {resume.template_id && `${resume.template_id} • `}{formatDate(resume.created_at)}
                                </span>
                            </div>
                        </div>
                        <div className="flex gap-1.5 shrink-0 ml-2">
                            <button
                                onClick={() => handleDownload(resume.id, resume.name)}
                                className="bg-[#f0fdf4] px-2 py-0.5 rounded-md text-[8px] text-[#1a9e60] hover:bg-[#dcfce7] transition-colors"
                            >
                                ⬇ Download
                            </button>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
};

export default GeneratedResumes;
```

- [ ] **Step 2: Verify build**

Run: `cd frontend && npx vite build --logLevel error 2>&1 | tail -5`
Expected: Build succeeds

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/dashboard/GeneratedResumes.jsx
git commit -m "refactor(dashboard): compact GeneratedResumes for bento layout

Show 2-3 recent resumes with Download pill, View All link.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 9: Update Dashboard Index Exports

**Files:**
- Modify: `frontend/src/components/dashboard/index.js`

- [ ] **Step 1: Replace index.js with updated exports**

```js
export { default as WelcomeHero } from './WelcomeHero';
export { default as CreditCard } from './CreditCard';
export { default as StreakCard } from './StreakCard';
export { default as QuickActions } from './QuickActions';
export { default as ResumeAnalytics } from './ResumeAnalytics';
export { default as SkillGapPills } from './SkillGapPills';
export { default as TopJobMatches } from './TopJobMatches';
export { default as RecentActivityFeed } from './RecentActivityFeed';
export { default as GeneratedResumes } from './GeneratedResumes';
export { default as ActionCenter } from './ActionCenter';
export { default as ResumeVersionControl } from './ResumeVersionControl';
export { default as AIInsightsCoach } from './AIInsightsCoach';
export { default as SkillGapRadar } from './SkillGapRadar';
export { default as RecentJobSearches } from './RecentJobSearches';
```

Note: Keep the old component exports — they're still referenced by their own files and might be used elsewhere. Removing them would break imports if any other page references them.

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/dashboard/index.js
git commit -m "feat(dashboard): update index exports with new bento components

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 10: Rewrite Dashboard.jsx with Bento Layout

**Files:**
- Modify: `frontend/src/pages/Dashboard.jsx`

This is the main orchestrator. It fetches all data and renders the bento grid.

- [ ] **Step 1: Rewrite Dashboard.jsx**

```jsx
import { useState, useEffect } from 'react';
import { getDashboardSummary, getUserDocuments } from '../api/dashboard';
import {
    WelcomeHero,
    CreditCard,
    StreakCard,
    QuickActions,
    ResumeAnalytics,
    SkillGapPills,
    TopJobMatches,
    RecentActivityFeed,
    GeneratedResumes,
} from '../components/dashboard';
import { useAppStore } from '../store/useAppStore';

const Dashboard = () => {
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState(null);
    const [dashboardData, setDashboardData] = useState({
        activities: [],
        streak: { days: 0, isActive: false },
    });
    const [documents, setDocuments] = useState([]);

    const userName = localStorage.getItem('userName') || 'User';
    const credits = useAppStore((state) => state.credits.balance);

    // Get rating results from Zustand store
    const ratingResults = useAppStore((state) => state.resumeRating.results);

    // Also read from localStorage as fallback (persists across sessions)
    const storedRating = (() => {
        try {
            const raw = localStorage.getItem('resumeRating_results');
            return raw ? JSON.parse(raw) : null;
        } catch {
            return null;
        }
    })();

    const effectiveRating = ratingResults?.overallScore ? ratingResults : storedRating;

    // Rating history from localStorage
    const ratingHistory = (() => {
        try {
            return JSON.parse(localStorage.getItem('uplyft-rating-history') || '[]');
        } catch {
            return [];
        }
    })();

    // Track new rating results to history
    useEffect(() => {
        if (ratingResults?.overallScore) {
            try {
                const stored = JSON.parse(localStorage.getItem('uplyft-rating-history') || '[]');
                const lastEntry = stored[stored.length - 1];
                if (!lastEntry || lastEntry.score !== ratingResults.overallScore) {
                    stored.push({
                        score: ratingResults.overallScore,
                        date: new Date().toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
                        timestamp: Date.now(),
                    });
                    localStorage.setItem('uplyft-rating-history', JSON.stringify(stored.slice(-20)));
                }
            } catch { /* ignore */ }
        }
    }, [ratingResults]);

    useEffect(() => {
        fetchData();
    }, []);

    const fetchData = async () => {
        try {
            setIsLoading(true);
            const [summaryData, docsData] = await Promise.all([
                getDashboardSummary().catch(() => ({})),
                getUserDocuments().catch(() => ({ documents: [] })),
            ]);

            setDashboardData({
                activities: summaryData.activities || [],
                streak: summaryData.streak || { days: 0, isActive: false },
            });
            setDocuments(docsData.documents || []);
        } catch (err) {
            console.error('Failed to fetch dashboard data:', err);
            setError('Failed to load dashboard data');
        } finally {
            setIsLoading(false);
        }
    };

    if (isLoading) {
        return (
            <div className="min-h-screen bg-[#f8fafc]">
                <div className="w-full max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
                    <div className="flex items-center justify-center py-20">
                        <div className="w-8 h-8 border-2 border-[#e2e8f0] border-t-[#4a93db] rounded-full animate-spin" />
                    </div>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="min-h-screen bg-[#f8fafc]">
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
        <div className="min-h-screen bg-[#f8fafc]">
            <div className="w-full max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-3">

                {/* Row 1: Welcome Hero + Credits + Streak */}
                <div className="grid grid-cols-1 md:grid-cols-[2.5fr_1fr_1fr] gap-3">
                    <WelcomeHero
                        userName={userName}
                        overallScore={effectiveRating?.overallScore ?? null}
                    />
                    <CreditCard balance={credits} />
                    <StreakCard
                        days={dashboardData.streak.days}
                        isActive={dashboardData.streak.isActive}
                    />
                </div>

                {/* Row 2: Quick Actions */}
                <QuickActions />

                {/* Row 3: Resume Analytics (full width) */}
                <ResumeAnalytics
                    ratingResults={effectiveRating}
                    ratingHistory={ratingHistory}
                />

                {/* Row 4: Skill Gap + Job Matches */}
                <div className="grid grid-cols-1 md:grid-cols-[3fr_2fr] gap-3">
                    <SkillGapPills ratingResults={effectiveRating} />
                    <TopJobMatches />
                </div>

                {/* Row 5: Recent Activity + Generated Resumes */}
                <div className="grid grid-cols-1 md:grid-cols-[1fr_2fr] gap-3">
                    <RecentActivityFeed
                        activities={dashboardData.activities}
                        documents={documents}
                    />
                    <GeneratedResumes />
                </div>
            </div>
        </div>
    );
};

export default Dashboard;
```

- [ ] **Step 2: Verify build**

Run: `cd frontend && npx vite build --logLevel error 2>&1 | tail -5`
Expected: Build succeeds with no errors

- [ ] **Step 3: Commit**

```bash
git add frontend/src/pages/Dashboard.jsx
git commit -m "feat(dashboard): rewrite Dashboard with bento box layout

Career Command Center layout:
- Row 1: Welcome hero + credits + streak
- Row 2: Quick actions strip
- Row 3: Resume Analytics (Scores/History toggle)
- Row 4: Skill Gap pills + Top Job Matches
- Row 5: Recent Activity + Generated Resumes

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

### Task 11: Full Build Verification and Responsive Check

**Files:**
- None (verification only)

- [ ] **Step 1: Run full frontend build**

Run: `cd frontend && npm run build 2>&1 | tail -20`
Expected: Build succeeds. No warnings about missing imports or unused variables.

- [ ] **Step 2: Verify no broken imports elsewhere**

Run: `cd frontend && grep -r "AIInsightsCoach\|SkillGapRadar\|RecentJobSearches" src/pages/ src/App.jsx --include="*.jsx" --include="*.js"`

Check that old component names are NOT imported in Dashboard.jsx anymore. If any other page imports them, those are fine — the components still exist.

- [ ] **Step 3: Commit all remaining changes (if any fixups needed)**

```bash
git add -A
git commit -m "fix(dashboard): address build issues from revamp

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

Only commit if there were actual fixes needed. If build passed clean, skip this step.
