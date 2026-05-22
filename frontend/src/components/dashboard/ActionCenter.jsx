import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Briefcase, ExternalLink, MapPin, Building2, Sparkles } from 'lucide-react';
import { getSuitableJobs } from '../../api/dashboard';

/**
 * Action Center Component
 * Contains "Apply to These Jobs" panel and "Resume Health Checklist"
 * Displays highest interview chance probability jobs from JobsForYou section
 */
const ActionCenter = ({ actions, checklist: propChecklist, onActionClick, onChecklistToggle: propOnChecklistToggle }) => {
    const navigate = useNavigate();
    const [suitableJobs, setSuitableJobs] = useState([]);
    const [ratingChecklist, setRatingChecklist] = useState([]);

    // Helper function to convert text into actionable task format
    const convertToTask = (text, type) => {
        // Remove any leading bullets or numbers
        let cleanText = text.replace(/^[-•\d.]+\s*/, '').trim();

        // Capitalize first letter
        cleanText = cleanText.charAt(0).toUpperCase() + cleanText.slice(1);

        // If text is too long, truncate and add ellipsis
        if (cleanText.length > 80) {
            cleanText = cleanText.substring(0, 77) + '...';
        }

        // Add action prefix based on type
        if (type === 'weakness') {
            // For weaknesses, frame as fixing/improving
            if (!cleanText.toLowerCase().startsWith('fix') &&
                !cleanText.toLowerCase().startsWith('improve') &&
                !cleanText.toLowerCase().startsWith('add') &&
                !cleanText.toLowerCase().startsWith('update')) {
                return `Fix: ${cleanText}`;
            }
        } else if (type === 'suggestion') {
            // For suggestions, frame as actionable improvements
            if (!cleanText.toLowerCase().startsWith('add') &&
                !cleanText.toLowerCase().startsWith('include') &&
                !cleanText.toLowerCase().startsWith('update') &&
                !cleanText.toLowerCase().startsWith('use')) {
                return `Improve: ${cleanText}`;
            }
        } else if (type === 'trend') {
            // For trends, frame as adapting to market
            if (!cleanText.toLowerCase().startsWith('highlight') &&
                !cleanText.toLowerCase().startsWith('emphasize') &&
                !cleanText.toLowerCase().startsWith('add')) {
                return `Add: ${cleanText}`;
            }
        }

        return cleanText;
    };

    // Load checklist items from Resume Rating results - prioritizing "Areas of Improvement"
    useEffect(() => {
        const persistedResults = localStorage.getItem('resumeRating_results');
        const savedCompletionState = localStorage.getItem('resumeHealthChecklist_completion');
        let completionMap = {};

        if (savedCompletionState) {
            try {
                completionMap = JSON.parse(savedCompletionState);
            } catch (e) {
                console.error('Error parsing completion state:', e);
            }
        }

        if (persistedResults) {
            try {
                const results = JSON.parse(persistedResults);
                const items = [];

                // Add weaknesses (Areas of Improvement) as HIGH priority items
                if (results.weaknesses && results.weaknesses.length > 0) {
                    results.weaknesses.slice(0, 4).forEach((weakness, idx) => {
                        const taskId = `weakness_${idx}`;
                        items.push({
                            id: taskId,
                            label: convertToTask(weakness, 'weakness'),
                            impact: 'High',
                            completed: completionMap[taskId] || false,
                            source: 'weakness',
                            priority: 1
                        });
                    });
                }

                // Add suggestions as MEDIUM priority items
                if (results.suggestions && results.suggestions.length > 0) {
                    results.suggestions.slice(0, 3).forEach((suggestion, idx) => {
                        const taskId = `suggestion_${idx}`;
                        items.push({
                            id: taskId,
                            label: convertToTask(suggestion, 'suggestion'),
                            impact: 'Medium',
                            completed: completionMap[taskId] || false,
                            source: 'suggestion',
                            priority: 2
                        });
                    });
                }

                // Add market trends as LOW priority items
                if (results.marketTrends && results.marketTrends.length > 0) {
                    results.marketTrends.slice(0, 2).forEach((trend, idx) => {
                        const taskId = `trend_${idx}`;
                        items.push({
                            id: taskId,
                            label: convertToTask(trend, 'trend'),
                            impact: 'Low',
                            completed: completionMap[taskId] || false,
                            source: 'trend',
                            priority: 3
                        });
                    });
                }

                // Sort by priority
                items.sort((a, b) => a.priority - b.priority);
                setRatingChecklist(items);
            } catch (e) {
                console.error('Error parsing resume rating results:', e);
            }
        }
    }, []);

    // Use rating checklist if available, otherwise fall back to prop checklist
    const checklist = ratingChecklist.length > 0 ? ratingChecklist : propChecklist;

    // Handle checklist toggle for rating checklist - with persistence
    const handleChecklistToggle = (index) => {
        if (ratingChecklist.length > 0) {
            const updatedChecklist = ratingChecklist.map((item, i) =>
                i === index ? { ...item, completed: !item.completed } : item
            );
            setRatingChecklist(updatedChecklist);

            // Persist completion state
            const completionMap = {};
            updatedChecklist.forEach(item => {
                if (item.id) {
                    completionMap[item.id] = item.completed;
                }
            });
            localStorage.setItem('resumeHealthChecklist_completion', JSON.stringify(completionMap));
        } else if (propOnChecklistToggle) {
            propOnChecklistToggle(index);
        }
    };

    // Load suitable jobs from API (user-specific data from backend)
    useEffect(() => {
        const fetchSuitableJobs = async () => {
            try {
                const data = await getSuitableJobs(5);
                setSuitableJobs(data.jobs || []);
            } catch (error) {
                console.error('Error fetching suitable jobs:', error);
                setSuitableJobs([]);
            }
        };

        fetchSuitableJobs();
    }, []);

    const handleJobClick = (job) => {
        // Open job posting in new tab
        const jobUrl = job.sourceUrl || job.applyUrl || '#';
        if (jobUrl && jobUrl !== '#') {
            window.open(jobUrl, '_blank', 'noopener,noreferrer');
        }
    };

    const handleViewAllJobs = () => {
        navigate('/jobs-for-you');
    };

    // Impact badge colors
    const getImpactColor = (impact) => {
        switch (impact?.toLowerCase()) {
            case 'high':
                return 'bg-red-50 text-red-600';
            case 'medium':
                return 'bg-yellow-50 text-yellow-600';
            case 'low':
                return 'bg-green-50 text-green-600';
            default:
                return 'bg-[var(--bg-elevated)] text-[var(--text-secondary)]';
        }
    };

    // Calculate checklist progress
    const completedItems = checklist?.filter(item => item.completed).length || 0;
    const totalItems = checklist?.length || 0;
    const progressPercentage = totalItems > 0 ? Math.round((completedItems / totalItems) * 100) : 0;

    return (
        <div className="grid md:grid-cols-2 gap-6">
            {/* Apply to These Jobs Panel */}
            <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-6">
                <div className="flex items-center justify-between mb-4">
                    <h2 className="text-lg font-semibold text-[var(--text-primary)] flex items-center gap-2">
                        <Briefcase className="w-5 h-5 text-[var(--accent-deep)]" />
                        Apply to These Jobs
                    </h2>
                    {suitableJobs.length > 0 && (
                        <button
                            onClick={handleViewAllJobs}
                            className="text-sm text-[var(--accent-deep)] hover:text-[var(--accent-deep)] font-medium"
                        >
                            View All →
                        </button>
                    )}
                </div>

                {suitableJobs.length > 0 ? (
                    <div className="space-y-3">
                        {suitableJobs.map((job, index) => (
                            <div
                                key={index}
                                onClick={() => handleJobClick(job)}
                                className="p-4 bg-[var(--bg-elevated)] rounded-xl hover:bg-[var(--accent-deep)]/10 hover:border-[var(--accent-primary)]/30 border border-transparent transition-all cursor-pointer group"
                            >
                                <div className="flex items-start gap-3">
                                    <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-[#2563b8]/20 to-[#2563b8]/20 flex items-center justify-center flex-shrink-0">
                                        <Building2 className="w-5 h-5 text-[var(--accent-deep)]" />
                                    </div>
                                    <div className="flex-1 min-w-0">
                                        <h3 className="text-sm font-semibold text-[var(--text-primary)] truncate group-hover:text-[var(--accent-deep)]">
                                            {job.title}
                                        </h3>
                                        <p className="text-xs text-[var(--text-secondary)]">{job.company}</p>
                                        <div className="flex items-center gap-2 mt-2">
                                            {job.location && (
                                                <span className="flex items-center gap-1 text-xs text-[var(--text-muted)]">
                                                    <MapPin className="w-3 h-3" />
                                                    {job.location}
                                                </span>
                                            )}
                                            {job.interviewProbability > 0 && (
                                                <span className="px-2 py-0.5 bg-green-100 text-green-700 text-xs rounded-full font-medium">
                                                    {job.interviewProbability}% Match
                                                </span>
                                            )}
                                        </div>
                                    </div>
                                    <ExternalLink className="w-4 h-4 text-[var(--text-muted)] group-hover:text-[var(--accent-deep)] flex-shrink-0" />
                                </div>
                            </div>
                        ))}
                    </div>
                ) : (
                    <div className="text-center py-8">
                        <div className="w-16 h-16 mx-auto mb-4 bg-[var(--accent-deep)]/10 rounded-full flex items-center justify-center">
                            <Briefcase className="w-8 h-8 text-[var(--accent-deep)]" />
                        </div>
                        <p className="text-[var(--text-primary)] font-medium">No jobs yet</p>
                        <p className="text-sm text-[var(--text-secondary)] mt-1">
                            Upload your resume to get job recommendations
                        </p>
                        <button
                            onClick={handleViewAllJobs}
                            className="mt-4 px-4 py-2 text-white rounded-lg text-sm font-medium hover:opacity-90 transition-colors"
                            style={{ background: 'linear-gradient(135deg, #4a93db, #2563b8, #2563b8)' }}
                        >
                            Find Jobs
                        </button>
                    </div>
                )}
            </div>

            {/* Resume Health Checklist */}
            <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-6">
                <div className="flex items-center justify-between mb-4">
                    <h2 className="text-lg font-semibold text-[var(--text-primary)]">Resume Health Checklist</h2>
                    <span className="text-sm text-[var(--text-secondary)]">
                        {completedItems}/{totalItems}
                    </span>
                </div>

                {/* Progress bar */}
                <div className="w-full h-2 bg-[var(--bg-elevated)] rounded-full mb-6 overflow-hidden">
                    <div
                        className="h-full rounded-full transition-all duration-500"
                        style={{ background: 'linear-gradient(90deg, #4a93db, #2563b8, #2563b8)', width: `${progressPercentage}%` }}
                    />
                </div>

                {checklist && checklist.length > 0 ? (
                    <div className="space-y-3">
                        {checklist.map((item, index) => (
                            <div
                                key={index}
                                className="flex items-center gap-3 p-3 rounded-lg hover:bg-[var(--bg-elevated)] transition-colors cursor-pointer"
                                onClick={() => handleChecklistToggle(index)}
                            >
                                <div className={`w-5 h-5 rounded border-2 flex items-center justify-center transition-colors ${item.completed
                                    ? 'bg-[var(--accent-green)] border-[var(--accent-green)]'
                                    : 'border-[var(--border-subtle)] hover:border-[var(--accent-green)]'
                                    }`}>
                                    {item.completed && (
                                        <svg xmlns="http://www.w3.org/2000/svg" className="h-3 w-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                                        </svg>
                                    )}
                                </div>
                                <span className={`flex-1 text-sm ${item.completed ? 'text-[var(--text-muted)] line-through' : 'text-[var(--text-secondary)]'}`}>
                                    {item.label}
                                </span>
                                <span className={`px-2 py-0.5 rounded text-xs font-medium ${getImpactColor(item.impact)}`}>
                                    {item.impact}
                                </span>
                            </div>
                        ))}
                    </div>
                ) : (
                    <div className="text-center py-8">
                        <p className="text-[var(--text-secondary)]">No checklist items available</p>
                    </div>
                )}

                {/* Completion message */}
                {progressPercentage === 100 && (
                    <div className="mt-4 p-4 bg-green-50 rounded-xl text-center">
                        <p className="text-green-700 font-medium flex items-center justify-center gap-2">
                            <Sparkles className="w-4 h-4" /> Resume health: Excellent!
                        </p>
                    </div>
                )}

                {/* View full analysis link */}
                <button
                    onClick={() => navigate('/resume-rating')}
                    className="mt-4 w-full py-2 text-sm font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors border border-[var(--border-subtle)] rounded-lg hover:border-[var(--border-active)]"
                >
                    View Full Analysis →
                </button>
            </div>
        </div>
    );
};

export default ActionCenter;