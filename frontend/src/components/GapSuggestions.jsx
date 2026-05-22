import React, { useState } from 'react';
import { Wrench, Scroll, Monitor, BookOpen, Award, Zap, BookText, Link2, FileText } from 'lucide-react';

/**
 * Gap analysis suggestions with tabbed interface — rich version.
 *
 * Handles both the old flat-string format (backward compat)
 * and the new structured format with tier/why/provider metadata.
 */
const GapSuggestions = ({ gapAnalysis }) => {
    const [activeTab, setActiveTab] = useState('skills');

    if (!gapAnalysis) {
        return null;
    }

    const tabs = [
        { id: 'skills', label: `Skills (${gapAnalysis.skills?.length || 0})`, Icon: Wrench },
        { id: 'certifications', label: `Certifications (${gapAnalysis.certifications?.length || 0})`, Icon: Scroll },
        { id: 'projects', label: `Projects (${gapAnalysis.projects?.length || 0})`, Icon: Monitor },
        { id: 'resources', label: `Resources (${gapAnalysis.resources?.length || 0})`, Icon: BookOpen },
    ];

    /* ── Priority / tier badge helpers ────────────────────────────────── */

    const priorityColor = (p) => {
        const val = (p || '').toLowerCase();
        if (val === 'critical') return 'bg-red-100 text-red-700';
        if (val === 'high') return 'bg-[var(--bg-elevated)] text-[#2563b8]';
        return 'bg-[var(--bg-elevated)] text-[#2563b8]';
    };

    const tierColor = (t) => {
        const val = (t || '').toLowerCase();
        if (val === 'core') return 'bg-[var(--bg-elevated)] text-[#2563b8]';
        if (val === 'role_specific') return 'bg-[rgba(74,147,219,0.1)] text-[#4a93db]';
        return 'bg-[var(--bg-elevated)] text-[var(--text-secondary)]';
    };

    const tierLabel = (t) => {
        const val = (t || '').toLowerCase();
        if (val === 'core') return 'Core';
        if (val === 'role_specific') return 'Role-specific';
        return 'Bonus';
    };

    const costBadge = (c) => {
        const val = (c || '').toLowerCase();
        if (val === 'free') return <span className="px-2 py-0.5 rounded-full text-xs bg-green-100 text-green-700">Free</span>;
        if (val === 'freemium') return <span className="px-2 py-0.5 rounded-full text-xs bg-yellow-100 text-yellow-700">Freemium</span>;
        return <span className="px-2 py-0.5 rounded-full text-xs bg-[var(--bg-elevated)] text-[var(--text-secondary)]">Paid</span>;
    };

    /* ── Tab renderers ────────────────────────────────────────────────── */

    const renderSkills = () => (
        <ul className="space-y-3">
            {gapAnalysis.skills?.map((item, i) => {
                const skill = typeof item === 'string' ? item : item.skill || item.name || '';
                const tier = typeof item === 'object' ? item.tier : '';
                const priority = typeof item === 'object' ? item.priority : '';
                const why = typeof item === 'object' ? item.why : '';
                return (
                    <li key={i} className="flex flex-col gap-1 p-4 bg-[var(--bg-elevated)] rounded-xl hover:bg-[var(--bg-elevated)] transition-colors">
                        <div className="flex items-center gap-2 flex-wrap">
                            <span className="text-[#1a9e60] mt-0.5">→</span>
                            <span className="text-primary font-medium">{skill}</span>
                            {tier && <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${tierColor(tier)}`}>{tierLabel(tier)}</span>}
                            {priority && <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${priorityColor(priority)}`}>{priority}</span>}
                        </div>
                        {why && <p className="text-sm text-muted ml-6">{why}</p>}
                    </li>
                );
            })}
        </ul>
    );

    const renderCertifications = () => (
        <ul className="space-y-3">
            {gapAnalysis.certifications?.map((item, i) => {
                const name = typeof item === 'string' ? item : item.name || '';
                const provider = typeof item === 'object' ? item.provider : '';
                const url = typeof item === 'object' ? item.url : '';
                const time = typeof item === 'object' ? item.time_to_complete : '';
                const cost = typeof item === 'object' ? item.cost : '';
                const why = typeof item === 'object' ? item.why : '';
                return (
                    <li key={i} className="p-4 bg-[var(--bg-elevated)] rounded-xl hover:bg-[var(--bg-elevated)] transition-colors">
                        <div className="flex items-center gap-2 flex-wrap">
                            <Award className="w-5 h-5 text-[#2563b8]" />
                            {url ? (
                                <a href={url} target="_blank" rel="noopener noreferrer"
                                    className="text-primary font-medium hover:text-[#6B2FD4] underline decoration-dotted">
                                    {name}
                                </a>
                            ) : (
                                <span className="text-primary font-medium">{name}</span>
                            )}
                            {provider && <span className="text-xs text-muted bg-[var(--bg-elevated)] px-2 py-0.5 rounded-full">{provider}</span>}
                            {cost && costBadge(cost)}
                        </div>
                        <div className="ml-6 mt-1 flex flex-wrap gap-3 text-sm text-muted">
                            {time && <span className="flex items-center gap-1"><Zap className="w-3 h-3" /> {time}</span>}
                            {why && <span>— {why}</span>}
                        </div>
                    </li>
                );
            })}
        </ul>
    );

    const renderProjects = () => (
        <ul className="space-y-3">
            {gapAnalysis.projects?.map((item, i) => {
                const name = typeof item === 'string' ? item : item.name || '';
                const desc = typeof item === 'object' ? item.description : '';
                const skills = typeof item === 'object' ? (item.skills_demonstrated || []) : [];
                const tools = typeof item === 'object' ? (item.tools || []) : [];
                const time = typeof item === 'object' ? item.time_estimate : '';
                const why = typeof item === 'object' ? item.why : '';
                return (
                    <li key={i} className="p-4 bg-[var(--bg-elevated)] rounded-xl hover:bg-[var(--bg-elevated)] transition-colors">
                        <div className="flex items-center gap-2">
                            <Zap className="w-5 h-5 text-[#2563b8]" />
                            <span className="text-primary font-medium">{name}</span>
                            {time && <span className="text-xs text-muted ml-auto flex items-center gap-1"><Zap className="w-3 h-3" /> {time}</span>}
                        </div>
                        {desc && <p className="text-sm text-secondary ml-6 mt-1">{desc}</p>}
                        {why && <p className="text-xs text-muted ml-6 mt-1 italic">{why}</p>}
                        {(skills.length > 0 || tools.length > 0) && (
                            <div className="ml-6 mt-2 flex flex-wrap gap-1.5">
                                {skills.map((s, j) => (
                                    <span key={`s-${j}`} className="px-2 py-0.5 rounded-full text-xs bg-[var(--bg-elevated)] text-[#2563b8]">{s}</span>
                                ))}
                                {tools.map((t, j) => (
                                    <span key={`t-${j}`} className="px-2 py-0.5 rounded-full text-xs bg-[var(--bg-elevated)] text-[#1a9e60]">{t}</span>
                                ))}
                            </div>
                        )}
                    </li>
                );
            })}
        </ul>
    );

    const renderResources = () => (
        <ul className="space-y-3">
            {gapAnalysis.resources?.map((item, i) => {
                const name = typeof item === 'string' ? item : item.name || '';
                const url = typeof item === 'object' ? item.url : '';
                const rtype = typeof item === 'object' ? (item.resource_type || item.type || 'course') : 'course';
                const provider = typeof item === 'object' ? item.provider : '';
                const cost = typeof item === 'object' ? item.cost : '';
                const why = typeof item === 'object' ? item.why : '';

                const typeLabel = {
                    official_docs: 'Docs',
                    course: 'Course',
                    tutorial: 'Tutorial',
                    hands_on_lab: 'Lab',
                }[rtype] || rtype;

                const TypeIcon = {
                    official_docs: BookText,
                    course: BookOpen,
                    tutorial: FileText,
                    hands_on_lab: Monitor,
                }[rtype] || FileText;

                return (
                    <li key={i} className="p-4 bg-[var(--bg-elevated)] rounded-xl hover:bg-[var(--bg-elevated)] transition-colors">
                        <div className="flex items-center gap-2 flex-wrap">
                            {url ? (
                                <a href={url} target="_blank" rel="noopener noreferrer"
                                    className="text-primary hover:text-[#6B2FD4] font-medium underline decoration-dotted flex items-center gap-1">
                                    <Link2 className="w-4 h-4" />
                                    <span>{name}</span>
                                </a>
                            ) : (
                                <div className="flex items-center gap-1">
                                    <FileText className="w-4 h-4" />
                                    <span className="text-primary font-medium">{name}</span>
                                </div>
                            )}
                            <span className="text-xs px-2 py-0.5 bg-[var(--bg-elevated)] text-[#2563b8] rounded-full ml-auto whitespace-nowrap flex items-center gap-1"><TypeIcon className="w-3 h-3" /> {typeLabel}</span>
                        </div>
                        <div className="ml-6 mt-1 flex flex-wrap items-center gap-2 text-sm text-muted">
                            {provider && <span className="text-xs bg-[var(--bg-elevated)] px-2 py-0.5 rounded-full">{provider}</span>}
                            {cost && costBadge(cost)}
                            {why && <span className="text-xs italic">— {why}</span>}
                        </div>
                    </li>
                );
            })}
        </ul>
    );

    const renderContent = () => {
        switch (activeTab) {
            case 'skills': return renderSkills();
            case 'certifications': return renderCertifications();
            case 'projects': return renderProjects();
            case 'resources': return renderResources();
            default: return null;
        }
    };

    return (
        <div>
            <h3 className="text-xl font-semibold mb-6 text-primary">Gap Analysis & Recommendations</h3>

            {/* Tab Navigation */}
            <div className="flex gap-2 mb-6 overflow-x-auto pb-2">
                {tabs.map(tab => (
                    <button
                        key={tab.id}
                        onClick={() => setActiveTab(tab.id)}
                        className={`flex items-center gap-2 px-4 py-2 rounded-xl font-medium text-sm whitespace-nowrap transition-all duration-200 ${activeTab === tab.id
                            ? 'bg-gradient-to-r from-[#4a93db] to-[#2563b8] text-white'
                            : 'bg-surface text-secondary hover:bg-[var(--bg-elevated)]'
                            }`}
                    >
                        <tab.Icon className="w-4 h-4" />
                        <span>{tab.label}</span>
                    </button>
                ))}
            </div>

            {/* Tab Content */}
            <div className="min-h-[200px]">
                {renderContent()}
            </div>
        </div>
    );
};

export default GapSuggestions;
