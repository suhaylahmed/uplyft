import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { RefreshCw, Loader2, BookOpen, Lightbulb, Users, AlertTriangle } from 'lucide-react';
import { getCompanyIntel, prepareInterview } from '../api/interviewPrep';

const InterviewPrepPage = () => {
    const { company } = useParams();
    const [intel, setIntel] = useState(null);
    const [matchedStories, setMatchedStories] = useState([]);
    const [loading, setLoading] = useState(true);
    const [refreshing, setRefreshing] = useState(false);
    const [error, setError] = useState(null);

    const fetchData = async (isRefresh = false) => {
        try {
            if (isRefresh) setRefreshing(true); else setLoading(true);
            const [intelData, prepData] = await Promise.all([
                getCompanyIntel(company),
                prepareInterview({ company }),
            ]);
            setIntel(intelData);
            setMatchedStories(Array.isArray(prepData?.matched_stories) ? prepData.matched_stories : []);
        } catch (err) {
            setError(err.message || 'Failed to load interview prep data');
        } finally {
            setLoading(false);
            setRefreshing(false);
        }
    };

    useEffect(() => { fetchData(); }, [company]);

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

    const sections = [
        { key: 'process_overview', label: 'Interview Process', icon: BookOpen, data: intel?.process_overview },
        { key: 'common_questions', label: 'Common Questions', icon: Lightbulb, data: intel?.common_questions },
        { key: 'culture_signals', label: 'Culture Signals', icon: Users, data: intel?.culture_signals },
        { key: 'quirks', label: 'Quirks & Notes', icon: AlertTriangle, data: intel?.known_quirks },
    ];

    return (
        <div className="max-w-6xl mx-auto px-6 py-8">
            <div className="flex items-center justify-between mb-6">
                <div>
                    <h1 className="text-2xl font-bold" style={{ color: 'var(--text-primary)' }}>
                        Interview Prep: {decodeURIComponent(company)}
                    </h1>
                    <p className="text-sm mt-1" style={{ color: 'var(--text-muted)' }}>Company intel and matched stories</p>
                </div>
                <button
                    onClick={() => fetchData(true)}
                    disabled={refreshing}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium border transition-colors disabled:opacity-50"
                    style={{ borderColor: 'var(--border-subtle)', color: 'var(--text-primary)' }}
                >
                    <RefreshCw className={`h-4 w-4 ${refreshing ? 'animate-spin' : ''}`} />
                    Refresh Intel
                </button>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Left Column — Company Intel */}
                <div className="space-y-4">
                    <h2 className="text-lg font-semibold" style={{ color: 'var(--text-primary)' }}>Company Intel</h2>
                    {sections.map(({ key, label, icon: Icon, data }) => (
                        <div key={key} className="rounded-xl border p-4" style={{ borderColor: 'var(--border-subtle)' }}>
                            <div className="flex items-center gap-2 mb-3">
                                <Icon className="h-4 w-4" style={{ color: '#4a93db' }} />
                                <h3 className="text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>{label}</h3>
                            </div>
                            {Array.isArray(data) ? (
                                <ul className="space-y-1.5">
                                    {data.map((item, i) => (
                                        <li key={i} className="text-sm pl-4 relative" style={{ color: 'var(--text-muted)' }}>
                                            <span className="absolute left-0">•</span> {typeof item === 'string' ? item : item.text || JSON.stringify(item)}
                                        </li>
                                    ))}
                                </ul>
                            ) : data ? (
                                <p className="text-sm" style={{ color: 'var(--text-muted)' }}>{typeof data === 'string' ? data : JSON.stringify(data)}</p>
                            ) : (
                                <p className="text-sm italic" style={{ color: 'var(--text-muted)' }}>No data available</p>
                            )}
                        </div>
                    ))}
                </div>

                {/* Right Column — Matched Stories */}
                <div className="space-y-4">
                    <h2 className="text-lg font-semibold" style={{ color: 'var(--text-primary)' }}>Matched Stories</h2>
                    {matchedStories.length === 0 ? (
                        <div className="rounded-xl border p-6 text-center" style={{ borderColor: 'var(--border-subtle)', backgroundColor: 'var(--bg-elevated)' }}>
                            <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
                                No matched stories yet. Add stories to your Story Bank first.
                            </p>
                        </div>
                    ) : (
                        matchedStories.map((story, i) => (
                            <div key={story.id || i} className="rounded-xl border p-4" style={{ borderColor: 'var(--border-subtle)' }}>
                                <p className="text-sm font-medium mb-2" style={{ color: 'var(--text-primary)' }}>
                                    {story.situation || 'Story'}
                                </p>
                                {story.relevance && (
                                    <p className="text-xs mb-2 px-2 py-1 rounded-full inline-block" style={{ backgroundColor: 'rgba(74,147,219,0.1)', color: '#4a93db' }}>
                                        {story.relevance}
                                    </p>
                                )}
                                {(story.tags || []).length > 0 && (
                                    <div className="flex flex-wrap gap-1 mt-2">
                                        {story.tags.map((tag) => (
                                            <span key={tag} className="px-2 py-0.5 rounded-full text-xs" style={{ backgroundColor: '#f3f4f6', color: 'var(--text-muted)' }}>
                                                {tag}
                                            </span>
                                        ))}
                                    </div>
                                )}
                            </div>
                        ))
                    )}
                </div>
            </div>
        </div>
    );
};

export default InterviewPrepPage;
