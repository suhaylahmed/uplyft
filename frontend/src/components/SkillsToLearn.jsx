import React from 'react';

/**
 * Skills to Learn component
 */
const SkillsToLearn = ({ skills }) => {
    if (!skills || skills.length === 0) {
        return <p className="text-muted text-sm">No skills to learn identified</p>;
    }

    return (
        <ul className="space-y-3">
            {skills.map((skill, i) => (
                <li
                    key={i}
                    className="flex items-center gap-4 p-4 bg-[var(--bg-elevated)] rounded-xl group hover:bg-[var(--bg-elevated)] transition-colors"
                >
                    <span className="flex-shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-[#2563b8] to-[#2563b8] text-white text-sm font-semibold flex items-center justify-center">
                        {i + 1}
                    </span>
                    <div className="flex-1">
                        <p className="text-primary font-medium">{skill.name || skill}</p>
                        {skill.reason && (
                            <p className="text-sm text-muted mt-1">{skill.reason}</p>
                        )}
                    </div>
                </li>
            ))}
        </ul>
    );
};

export default SkillsToLearn;