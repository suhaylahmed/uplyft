import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getResumeRating } from '../../api/dashboard';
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

const ResumeAnalytics = ({ ratingResults: propResults, ratingHistory: propHistory }) => {
    const [view, setView] = useState('scores');
    const [dbRating, setDbRating] = useState(null);
    const [dbHistory, setDbHistory] = useState([]);
    const [loading, setLoading] = useState(true);
    const navigate = useNavigate();

    // Fetch persisted rating from backend on mount
    useEffect(() => {
        const fetchRating = async () => {
            try {
                const data = await getResumeRating();
                if (data.latest_rating) {
                    setDbRating(data.latest_rating);
                }
                if (data.rating_history && data.rating_history.length > 0) {
                    setDbHistory(data.rating_history);
                }
            } catch {
                // silently fail — will use prop data or show empty state
            } finally {
                setLoading(false);
            }
        };
        fetchRating();
    }, []);

    // Prefer prop data (current session) over DB data (persisted)
    const ratingResults = propResults || dbRating;
    const ratingHistory = (propHistory && propHistory.length > 0) ? propHistory : dbHistory;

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

    if (loading && !propResults) {
        return (
            <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-5 h-full flex flex-col items-center justify-center overflow-hidden relative">
                <div className="animate-pulse space-y-3 w-full">
                    <div className="h-12 bg-[#f1f5f9] rounded-lg" />
                    <div className="h-4 bg-[#f1f5f9] rounded w-3/4" />
                    <div className="h-4 bg-[#f1f5f9] rounded w-1/2" />
                    <div className="h-4 bg-[#f1f5f9] rounded w-2/3" />
                </div>
            </div>
        );
    }

    if (!scores && (!ratingHistory || ratingHistory.length === 0)) {
        return (
            <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-5 text-center h-full flex flex-col items-center justify-center overflow-hidden relative">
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
        <div className="bg-white border border-[#e2e8f0] rounded-[14px] p-5 h-full flex flex-col overflow-hidden relative">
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
