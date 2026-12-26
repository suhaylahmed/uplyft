import React, { useState, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { TEMPLATES, TEMPLATE_LIST } from '../templates/index.js';

const SAMPLE_RESUME = {
    contact: {
        name: 'Alex Johnson',
        email: 'alex@email.com',
        phone: '(555) 987-6543',
        website: 'alexjohnson.dev',
        location: 'San Francisco, CA',
        linkedin: 'linkedin.com/in/alexjohnson',
    },
    summary:
        'Full-stack software engineer with 4+ years of experience building scalable web applications and distributed systems. Proficient in React, Node.js, and cloud infrastructure with a passion for clean, maintainable code.',
    experience: [
        {
            company: 'Stripe',
            role: 'Software Engineer',
            dates: 'Jan 2023 – Present',
            location: 'San Francisco, CA',
            bullets: [
                'Architected real-time payment processing pipeline handling 10K+ TPS with 99.99% uptime',
                'Led migration from monolith to microservices architecture, reducing deployment time by 60%',
                'Mentored 3 junior engineers and established team-wide code review standards',
            ],
        },
        {
            company: 'Notion',
            role: 'Frontend Engineer',
            dates: 'Jun 2021 – Dec 2022',
            location: 'New York, NY',
            bullets: [
                'Developed collaborative real-time editing features used by 2M+ daily active users',
                'Reduced frontend bundle size by 35% through strategic code splitting and lazy loading',
            ],
        },
    ],
    education: [
        {
            institution: 'Stanford University',
            degree: 'B.S. Computer Science',
            dates: 'Sep 2017 – Jun 2021',
            gpa: '3.85/4.0',
            details: [
                "Dean's List — All Quarters",
                'Teaching Assistant, CS 106B: Programming Abstractions',
            ],
        },
    ],
    projects: [
        {
            name: 'DevBoard',
            description:
                'Open-source developer dashboard aggregating GitHub, Jira, and CI/CD metrics',
            technologies: 'React, GraphQL, PostgreSQL, Docker',
            bullets: [
                'Built real-time analytics dashboard serving 5,000+ developers across 200+ organizations',
                'Achieved 850+ GitHub stars with active open-source community contributions',
            ],
        },
    ],
    skills: [
        { category: 'Languages', items: ['JavaScript', 'TypeScript', 'Python', 'Go', 'SQL'] },
        { category: 'Frameworks', items: ['React', 'Node.js', 'Next.js', 'FastAPI', 'Express'] },
        { category: 'Tools & Infrastructure', items: ['Docker', 'AWS', 'PostgreSQL', 'Redis', 'Git'] },
    ],
};

const TemplateSelectionModal = ({
    isOpen,
    onClose,
    initialTemplate,
    onApplyTemplate,
    applyLabel = 'Apply Template',
    hint = 'You can change your template anytime from the editor',
}) => {
    const [selected, setSelected] = useState(initialTemplate || 'ats_classic');

    useEffect(() => {
        if (isOpen) {
            setSelected(initialTemplate || 'ats_classic');
            document.body.style.overflow = 'hidden';
        }
        return () => {
            document.body.style.overflow = '';
        };
    }, [isOpen, initialTemplate]);

    useEffect(() => {
        const handleEsc = (e) => {
            if (e.key === 'Escape') onClose();
        };
        if (isOpen) window.addEventListener('keydown', handleEsc);
        return () => window.removeEventListener('keydown', handleEsc);
    }, [isOpen, onClose]);

    if (!isOpen) return null;

    const TemplateComponent = TEMPLATES[selected]?.component;
    const templateInfo = TEMPLATES[selected];

    const handleApply = () => {
        onApplyTemplate(selected);
        onClose();
    };

    // Rendered in <body> so no page's stacking context can put the navbar on top of it.
    return createPortal(
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6">
            {/* Backdrop */}
            <div
                className="absolute inset-0 bg-black/30 backdrop-blur-sm"
                onClick={onClose}
            />

            {/* Modal */}
            <div className="relative bg-[var(--bg-secondary)] rounded-2xl w-full max-w-[1100px] h-[90vh] sm:h-[85vh] max-h-[780px] flex flex-col animate-scale-in overflow-hidden">
                {/* Header */}
                <div className="px-5 sm:px-6 py-4 border-b border-borderLight flex items-center justify-between flex-shrink-0">
                    <div>
                        <h2 className="text-lg sm:text-xl font-bold text-primary">Choose Your Template</h2>
                        <p className="text-xs sm:text-sm text-secondary mt-0.5">
                            Pick a layout that matches your style
                        </p>
                    </div>
                    <button
                        onClick={onClose}
                        className="p-2 rounded-xl hover:bg-[var(--bg-elevated)] text-muted hover:text-primary transition-colors"
                    >
                        <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                        </svg>
                    </button>
                </div>

                {/* Body */}
                <div className="flex-1 flex flex-col md:flex-row overflow-hidden">
                    {/* Left: Template List */}
                    <div
                        className="w-full md:w-[260px] lg:w-[300px] border-b md:border-b-0 md:border-r border-borderLight overflow-y-auto p-3 space-y-2 flex-shrink-0 max-h-[35vh] md:max-h-none"
                        style={{ scrollbarWidth: 'thin', scrollbarColor: '#4a93db transparent' }}
                    >
                        {TEMPLATE_LIST.map((t) => {
                            const isSelected = selected === t.id;
                            return (
                                <button
                                    key={t.id}
                                    onClick={() => setSelected(t.id)}
                                    className={`w-full p-3 rounded-xl border-2 transition-all duration-200 text-left group ${
                                        isSelected
                                            ? 'border-[var(--border-active)] bg-[var(--bg-elevated)]/60'
                                            : 'border-transparent bg-[var(--bg-elevated)]/50 hover:bg-[var(--bg-elevated)] hover:border-[var(--border-subtle)]'
                                    }`}
                                >
                                    <div className="flex items-center gap-3">
                                        <div
                                            className="w-8 h-10 rounded-md flex-shrink-0 transition-transform group-hover:scale-105"
                                            style={{
                                                backgroundColor: t.preview_color || '#e5e7eb',
                                                opacity: 0.85,
                                            }}
                                        />
                                        <div className="min-w-0 flex-1">
                                            <p
                                                className={`text-sm font-semibold truncate ${
                                                    isSelected ? 'text-[#4a93db]' : 'text-primary'
                                                }`}
                                            >
                                                {t.name}
                                            </p>
                                            <p className="text-xs text-muted truncate mt-0.5">
                                                {t.recommended_for?.join(' · ')}
                                            </p>
                                            <div className="flex flex-wrap gap-1 mt-1.5">
                                                {t.tags?.slice(0, 3).map((tag) => (
                                                    <span
                                                        key={tag}
                                                        className={`text-[10px] px-1.5 py-0.5 rounded-full ${
                                                            isSelected
                                                                ? 'bg-[var(--bg-elevated)] text-[#4a93db]'                                                                : 'bg-[var(--bg-elevated)] text-[var(--text-muted)]'
                                                        }`}
                                                    >
                                                        {tag}
                                                    </span>
                                                ))}
                                            </div>
                                        </div>
                                        {isSelected && (
                                            <svg
                                                className="w-5 h-5 text-[#4a93db] flex-shrink-0"
                                                fill="currentColor"
                                                viewBox="0 0 20 20"
                                            >
                                                <path
                                                    fillRule="evenodd"
                                                    d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                                                    clipRule="evenodd"
                                                />
                                            </svg>
                                        )}
                                    </div>
                                </button>
                            );
                        })}
                    </div>

                    {/* Right: Preview */}
                    <div className="flex-1 bg-[var(--bg-elevated)]/80 overflow-hidden flex flex-col min-h-0">
                        {/* Preview header bar */}
                        <div className="px-4 py-2.5 border-b border-borderLight bg-[var(--bg-secondary)]/60 flex items-center gap-2 flex-shrink-0">
                            <div className="flex gap-1.5">
                                <div className="w-2.5 h-2.5 rounded-full bg-red-300" />
                                <div className="w-2.5 h-2.5 rounded-full bg-yellow-300" />
                                <div className="w-2.5 h-2.5 rounded-full bg-green-300" />
                            </div>
                            <span className="text-xs text-muted font-medium ml-1">
                                Preview — {templateInfo?.name}
                            </span>
                        </div>

                        {/* Preview content */}
                        <div
                            className="flex-1 overflow-y-auto p-4 sm:p-6"
                            style={{ scrollbarWidth: 'thin', scrollbarColor: '#4a93db transparent' }}
                        >
                            <div
                                className="bg-white rounded-lg mx-auto overflow-hidden"
                                style={{ zoom: 0.55, maxWidth: '850px' }}
                            >
                                {TemplateComponent && (
                                    <TemplateComponent resume={SAMPLE_RESUME} />
                                )}
                            </div>
                        </div>
                    </div>
                </div>

                {/* Footer */}
                <div className="px-5 sm:px-6 py-4 border-t border-borderLight flex items-center justify-between flex-shrink-0 bg-[var(--bg-secondary)]">
                    <p className="text-xs text-muted hidden sm:block">
                        {hint}
                    </p>
                    <button
                        onClick={handleApply}
                        className="btn-primary px-8 py-2.5 text-sm font-medium ml-auto"
                    >
                        {applyLabel}
                    </button>
                </div>
            </div>
        </div>,
        document.body
    );
};

export default TemplateSelectionModal;
