import { formatDistanceToNow } from 'date-fns';
import { BarChart3, Sparkles, Briefcase, Target, FileText, ClipboardList, FileCheck } from 'lucide-react';

const ACTIVITY_ICONS = {
    resume_rated: { icon: <BarChart3 className="w-3.5 h-3.5" style={{ color: 'var(--accent-primary)' }} />, bg: 'bg-[rgba(74,147,219,0.08)]' },
    resume_enhanced: { icon: <Sparkles className="w-3.5 h-3.5" style={{ color: 'var(--accent-purple)' }} />, bg: 'bg-[rgba(124,58,237,0.08)]' },
    job_search: { icon: <Briefcase className="w-3.5 h-3.5" style={{ color: 'var(--accent-amber)' }} />, bg: 'bg-[rgba(217,119,6,0.08)]' },
    resume_tailored: { icon: <Target className="w-3.5 h-3.5" style={{ color: 'var(--accent-green)' }} />, bg: 'bg-[rgba(5,150,105,0.08)]' },
    resume_built: { icon: <FileText className="w-3.5 h-3.5" style={{ color: 'var(--accent-pink)' }} />, bg: 'bg-[rgba(236,72,153,0.08)]' },
    resume: { icon: <FileCheck className="w-3.5 h-3.5" style={{ color: 'var(--accent-primary)' }} />, bg: 'bg-[rgba(74,147,219,0.08)]' },
    review: { icon: <BarChart3 className="w-3.5 h-3.5" style={{ color: 'var(--accent-primary)' }} />, bg: 'bg-[rgba(74,147,219,0.08)]' },
    application: { icon: <Briefcase className="w-3.5 h-3.5" style={{ color: 'var(--accent-amber)' }} />, bg: 'bg-[rgba(217,119,6,0.08)]' },
};

const DEFAULT_ICON = { icon: <ClipboardList className="w-3.5 h-3.5 text-[var(--text-muted)]" />, bg: 'bg-[var(--bg-elevated)]' };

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
            <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-4">
                <h2 className="text-xs font-semibold text-[var(--text-primary)] mb-3">Recent Activity</h2>
                <p className="text-[9px] text-[var(--text-muted)]">Your activity will appear here as you use Uplyft</p>
            </div>
        );
    }

    return (
        <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-4">
            <h2 className="text-xs font-semibold text-[var(--text-primary)] mb-3">Recent Activity</h2>
            <div className="flex flex-col gap-2.5 text-[9px] text-[var(--text-secondary)]">
                {allActivities.map((activity, i) => {
                    const { icon, bg } = ACTIVITY_ICONS[activity.type] || DEFAULT_ICON;
                    return (
                        <div key={activity.id || i} className="flex gap-2 items-center">
                            <span className={`relative w-6 h-6 ${bg} rounded-md flex items-center justify-center shrink-0`}>
                                {icon}
                                {i === 0 && <span className="absolute -top-0.5 -right-0.5 w-2 h-2 bg-[var(--accent-green)] rounded-full animate-pulse" />}
                            </span>
                            <div className="min-w-0">
                                <div className="text-[var(--text-primary)] truncate">{activity.title}</div>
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
