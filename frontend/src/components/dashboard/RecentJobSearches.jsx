import React, { useState, useEffect } from 'react';
import { Briefcase, ExternalLink, MapPin, TrendingUp, ArrowRight, Loader2, Search } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { getSuitableJobs } from '../../api/dashboard';

/**
 * Recent Job Searches Component
 * Shows the user's most recent job search results as a reminder to apply.
 * Pulls from the /dashboard/suitable-jobs endpoint.
 */
const RecentJobSearches = () => {
    const [jobs, setJobs] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const navigate = useNavigate();

    useEffect(() => {
        fetchRecentJobs();
    }, []);

    const fetchRecentJobs = async () => {
        try {
            setLoading(true);
            const data = await getSuitableJobs(8);
            setJobs(data.jobs || []);
            setError(null);
        } catch (err) {
            console.error('Failed to fetch recent jobs:', err);
            setError('Failed to load recent jobs');
        } finally {
            setLoading(false);
        }
    };


    if (loading) {
        return (
            <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-6">
                <div className="flex items-center gap-3 mb-4">
                    <Briefcase className="w-5 h-5 text-[var(--accent-primary)]" />
                    <h2 className="text-lg font-semibold text-[var(--text-primary)]">Recent Job Matches</h2>
                </div>
                <div className="flex items-center justify-center py-8">
                    <Loader2 className="w-6 h-6 text-[var(--accent-primary)] animate-spin" />
                </div>
            </div>
        );
    }

    if (error || jobs.length === 0) {
        return (
            <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-6">
                <div className="flex items-center gap-3 mb-4">
                    <Briefcase className="w-5 h-5 text-[var(--accent-primary)]" />
                    <h2 className="text-lg font-semibold text-[var(--text-primary)]">Recent Job Matches</h2>
                </div>
                <div className="text-center py-8">
                    <Search className="w-10 h-10 text-[var(--text-muted)] mx-auto mb-3" />
                    <p className="text-[var(--text-secondary)] text-sm mb-3">No recent job searches yet</p>
                    <button
                        onClick={() => navigate('/jobs-for-you')}
                        className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-[var(--accent-primary)] rounded-lg hover:bg-[var(--accent-deep)] transition-colors"
                    >
                        Find Jobs For You
                        <ArrowRight className="w-4 h-4" />
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-6">
            <div className="flex items-center justify-between mb-5">
                <div className="flex items-center gap-3">
                    <Briefcase className="w-5 h-5 text-[var(--accent-primary)]" />
                    <div>
                        <h2 className="text-lg font-semibold text-[var(--text-primary)]">Recent Job Matches</h2>
                        <p className="text-xs text-[var(--text-muted)]">From your latest search — don't forget to apply!</p>
                    </div>
                </div>
                <button
                    onClick={() => navigate('/jobs-for-you')}
                    className="text-sm text-[var(--accent-primary)] hover:text-[var(--accent-deep)] font-medium flex items-center gap-1 transition-colors"
                >
                    View All
                    <ArrowRight className="w-3.5 h-3.5" />
                </button>
            </div>

            <div className="space-y-3">
                {jobs.map((job, index) => (
                    <div
                        key={job.id || index}
                        className="group flex items-center justify-between p-3.5 rounded-xl border border-[rgba(74,147,219,0.08)] hover:border-[rgba(74,147,219,0.25)] hover:bg-[rgba(74,147,219,0.02)] transition-all"
                    >
                        <div className="flex-1 min-w-0 mr-3">
                            <h3 className="text-sm font-medium text-[var(--text-primary)] truncate">
                                {job.title}
                            </h3>
                            <div className="flex items-center gap-3 mt-1">
                                <span className="text-xs text-[var(--text-secondary)] truncate">{job.company}</span>
                                {job.location && (
                                    <span className="flex items-center gap-1 text-xs text-[var(--text-muted)]">
                                        <MapPin className="w-3 h-3" />
                                        <span className="truncate max-w-[120px]">{job.location}</span>
                                    </span>
                                )}
                            </div>
                        </div>

                        <div className="flex items-center gap-3 shrink-0">
                            {job.applyUrl && job.applyUrl !== '#' && (
                                <a
                                    href={job.applyUrl}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="p-1.5 rounded-lg text-[var(--text-muted)] hover:text-[var(--accent-primary)] hover:bg-[rgba(74,147,219,0.08)] transition-colors"
                                    title="Apply"
                                >
                                    <ExternalLink className="w-4 h-4" />
                                </a>
                            )}
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
};

export default RecentJobSearches;
