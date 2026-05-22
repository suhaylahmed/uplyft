import { useNavigate } from 'react-router-dom';
import { Check, X } from 'lucide-react';

const SkillGapPills = ({ ratingResults }) => {
    const navigate = useNavigate();

    const keywordsAnalysis = ratingResults?.keywordsAnalysis;
    const present = keywordsAnalysis?.present || [];
    const missing = keywordsAnalysis?.missing || [];

    if (present.length === 0 && missing.length === 0) {
        return (
            <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-4">
                <h2 className="text-xs font-semibold text-[var(--text-primary)] mb-3">Skill Gap Analysis</h2>
                <p className="text-[10px] text-[var(--text-muted)] mb-3">Rate your resume to analyze skill gaps</p>
                <button
                    onClick={() => navigate('/resume-rating')}
                    className="text-[10px] font-medium text-[var(--accent-primary)] hover:text-[var(--accent-deep)] transition-colors"
                >
                    Rate Resume →
                </button>
            </div>
        );
    }

    const total = present.length + missing.length;
    const coverage = total > 0 ? Math.round((present.length / total) * 100) : 0;

    return (
        <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-4">
            <h2 className="text-xs font-semibold text-[var(--text-primary)] mb-3">Skill Gap Analysis</h2>
            <div className="flex gap-1.5 flex-wrap">
                {present.map((skill) => (
                    <span
                        key={skill}
                        className="bg-[#dcfce7] text-[#166534] text-[9px] px-2.5 py-1 rounded-full"
                    >
                        <Check className="w-3 h-3 inline-block mr-0.5" />{skill}
                    </span>
                ))}
                {missing.map((skill) => (
                    <span
                        key={skill}
                        className="bg-[#fee2e2] text-[#991b1b] text-[9px] px-2.5 py-1 rounded-full"
                    >
                        <X className="w-3 h-3 inline-block mr-0.5" />{skill}
                    </span>
                ))}
            </div>
            <div className="mt-2.5 flex gap-4 text-[9px] text-[var(--text-secondary)]">
                <span className="flex items-center gap-0.5"><Check className="w-3 h-3" /> {present.length} matched</span>
                <span className="flex items-center gap-0.5"><X className="w-3 h-3" /> {missing.length} gaps</span>
                <span className="text-[var(--accent-primary)] font-semibold">{coverage}% coverage</span>
            </div>
        </div>
    );
};

export default SkillGapPills;
