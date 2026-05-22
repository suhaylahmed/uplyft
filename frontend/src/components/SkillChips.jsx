import React from 'react';

const SkillChips = ({ skills, type = 'matched' }) => {
    if (!skills || skills.length === 0) {
        return <p className="text-muted text-sm">No skills detected</p>;
    }

    return (
        <div className="flex flex-wrap gap-2">
            {skills.map((skill, i) => (
                <span
                    key={i}
                    className={`px-4 py-2 rounded-full text-sm font-medium transition-all duration-200 ${type === 'matched'
                            ? 'bg-gradient-to-r from-[#4a93db] to-[#2563b8] text-white'
                            : 'bg-[var(--bg-elevated)] text-[#2563b8] border border-[var(--border-active)] hover:bg-[var(--bg-elevated)]'
                        }`}
                >
                    {skill}
                </span>
            ))}
        </div>
    );
};

export default SkillChips;