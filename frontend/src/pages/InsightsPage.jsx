import React, { useState, useEffect } from 'react';
import { Loader2, Lightbulb } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, PieChart, Pie, Cell, ResponsiveContainer } from 'recharts';
import { getAnalysis, getRecommendations } from '../api/patterns';

const COLORS = ['#4a93db', '#2563eb', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4', '#84cc16'];

const InsightsPage = () => {
    const [analysis, setAnalysis] = useState(null);
    const [recommendations, setRecommendations] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        const fetchData = async () => {
            try {
                setLoading(true);
                const [analysisData, recsData] = await Promise.all([
                    getAnalysis(),
                    getRecommendations(),
                ]);
                setAnalysis(analysisData);
                setRecommendations(Array.isArray(recsData) ? recsData : recsData?.recommendations || []);
            } catch (err) {
                setError(err.message || 'Failed to load insights');
            } finally {
                setLoading(false);
            }
        };
        fetchData();
    }, []);

    if (loading) {
        return (
            <div className="flex items-center justify-center min-h-[60vh]">
                <Loader2 className="h-8 w-8 animate-spin" style={{ color: 'var(--text-muted)' }} />
            </div>
        );
    }

    if (error) {
        return (
            <div className="max-w-4xl mx-auto px-6 py-12">
                <div className="rounded-xl border p-6 text-center" style={{ borderColor: 'var(--border-subtle)', backgroundColor: 'var(--bg-elevated)' }}>
                    <p className="text-red-600 font-medium">{error}</p>
                </div>
            </div>
        );
    }

    const archetypeData = Array.isArray(analysis?.archetype_stats)
        ? analysis.archetype_stats.map((s) => ({ name: s.archetype, rate: Math.round(s.success_rate) }))
        : [];

    const rejectionData = Array.isArray(analysis?.rejection_analysis)
        ? analysis.rejection_analysis.map((r) => ({ name: r.stage, value: r.count }))
        : [];

    return (
        <div className="max-w-5xl mx-auto px-6 py-8">
            <h1 className="text-2xl font-bold mb-6" style={{ color: 'var(--text-primary)' }}>Insights</h1>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
                {/* Archetype Success Rate */}
                <div className="rounded-xl border p-5" style={{ borderColor: 'var(--border-subtle)' }}>
                    <h2 className="text-sm font-semibold mb-4" style={{ color: 'var(--text-primary)' }}>Archetype Success Rate</h2>
                    {archetypeData.length > 0 ? (
                        <ResponsiveContainer width="100%" height={280}>
                            <BarChart data={archetypeData} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
                                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
                                <XAxis dataKey="name" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                                <YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} unit="%" />
                                <Tooltip />
                                <Bar dataKey="rate" fill="#4a93db" radius={[4, 4, 0, 0]} />
                            </BarChart>
                        </ResponsiveContainer>
                    ) : (
                        <p className="text-sm text-center py-8" style={{ color: 'var(--text-muted)' }}>Not enough data yet</p>
                    )}
                </div>

                {/* Rejection Stage Distribution */}
                <div className="rounded-xl border p-5" style={{ borderColor: 'var(--border-subtle)' }}>
                    <h2 className="text-sm font-semibold mb-4" style={{ color: 'var(--text-primary)' }}>Rejection Stage Distribution</h2>
                    {rejectionData.length > 0 ? (
                        <ResponsiveContainer width="100%" height={280}>
                            <PieChart>
                                <Pie data={rejectionData} cx="50%" cy="50%" outerRadius={100} dataKey="value" nameKey="name" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}>
                                    {rejectionData.map((_, index) => (
                                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                    ))}
                                </Pie>
                                <Tooltip />
                            </PieChart>
                        </ResponsiveContainer>
                    ) : (
                        <p className="text-sm text-center py-8" style={{ color: 'var(--text-muted)' }}>Not enough data yet</p>
                    )}
                </div>
            </div>

            {/* Recommendations */}
            <div>
                <h2 className="text-lg font-semibold mb-4" style={{ color: 'var(--text-primary)' }}>Recommendations</h2>
                {recommendations.length === 0 ? (
                    <div className="rounded-xl border p-6 text-center" style={{ borderColor: 'var(--border-subtle)', backgroundColor: 'var(--bg-elevated)' }}>
                        <p className="text-sm" style={{ color: 'var(--text-muted)' }}>No recommendations yet. Keep applying to generate insights!</p>
                    </div>
                ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {recommendations.map((rec, i) => (
                            <div key={i} className="rounded-xl border p-4" style={{ borderColor: 'var(--border-subtle)' }}>
                                <div className="flex items-start gap-3">
                                    <Lightbulb className="h-5 w-5 flex-shrink-0 mt-0.5" style={{ color: '#f59e0b' }} />
                                    <div>
                                        <h3 className="text-sm font-semibold mb-1" style={{ color: 'var(--text-primary)' }}>
                                            {rec.category || rec.title || 'Recommendation'}
                                        </h3>
                                        <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
                                            {rec.insight || rec.description || ''}
                                        </p>
                                        {rec.recommendation && rec.recommendation !== rec.insight && (
                                            <p className="text-sm mt-1 font-medium" style={{ color: '#4a93db' }}>
                                                → {rec.recommendation}
                                            </p>
                                        )}
                                        {rec.action_items && Array.isArray(rec.action_items) && (
                                            <ul className="mt-2 space-y-1">
                                                {rec.action_items.map((item, j) => (
                                                    <li key={j} className="text-xs pl-3 relative" style={{ color: 'var(--text-muted)' }}>
                                                        <span className="absolute left-0">→</span> {item}
                                                    </li>
                                                ))}
                                            </ul>
                                        )}
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
};

export default InsightsPage;
