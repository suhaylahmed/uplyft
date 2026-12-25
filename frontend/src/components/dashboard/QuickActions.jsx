import { useNavigate } from 'react-router-dom';
import { BarChart3, Sparkles, Target, Briefcase, FileText } from 'lucide-react';

const actions = [
    { icon: BarChart3, label: 'Rate Resume', path: '/resume-rating', color: 'var(--accent-primary)' },
    { icon: Sparkles, label: 'Enhance', path: '/enhance-resume', color: 'var(--accent-purple)' },
    { icon: Target, label: 'Tailor to JD', path: '/tailor-resume', color: 'var(--accent-green)' },
    { icon: Briefcase, label: 'Find Jobs', path: '/jobs-for-you', color: 'var(--accent-amber)' },
    { icon: FileText, label: 'Build Resume', path: '/resume-builder', color: 'var(--accent-pink)' },
];

const QuickActions = () => {
    const navigate = useNavigate();

    return (
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
            {actions.map((action) => (
                <button
                    key={action.path}
                    onClick={() => navigate(action.path)}
                    className="min-w-0 bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-[14px] p-3 text-center text-[var(--text-secondary)] hover:border-[var(--border-active)] hover:bg-[var(--bg-elevated)] card-hover cursor-pointer"
                >
                    <div className="mb-1">
                        <action.icon className="w-4 h-4 mx-auto" style={{ color: action.color }} />
                    </div>
                    <div className="text-xs font-medium">{action.label}</div>
                </button>
            ))}
        </div>
    );
};

export default QuickActions;
