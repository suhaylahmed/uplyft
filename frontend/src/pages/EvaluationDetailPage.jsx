import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, ChevronDown, ChevronUp, Shield, ShieldAlert, ShieldCheck } from 'lucide-react';
import { getEvaluation } from '../api/evaluation';

const BLOCK_LABELS = {
    A: 'Role Summary',
    B: 'Resume Match',
    C: 'Level & Strategy',
    D: 'Compensation Intel',
    E: 'Personalization Plan',
    F: 'Interview Prep',
    G: 'Posting Legitimacy',
};

const scoreColor = (score) => {
    if (score >= 4) return '#16a34a';
    if (score >= 3) return '#ca8a04';
    if (score >= 2) return '#ea580c';
    return '#dc2626';
};

const LegitimacyBadge = ({ level }) => {
    const config = {
        HIGH_CONFIDENCE: { icon: ShieldCheck, color: '#16a34a', bg: '#f0fdf4', label: 'High Confidence' },
        PROCEED_WITH_CAUTION: { icon: Shield, color: '#ca8a04', bg: '#fefce8', label: 'Proceed with Caution' },
        SUSPICIOUS: { icon: ShieldAlert, color: '#dc2626', bg: '#fef2f2', label: 'Suspicious' },
    };
    const c = config[level] || config.HIGH_CONFIDENCE;
    const Icon = c.icon;
    return (
        <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-medium" style={{ backgroundColor: c.bg, color: c.color }}>
            <Icon className="h-4 w-4" />
            {c.label}
        </span>
    );
};

const EvaluationDetailPage = () => {
    const { id } = useParams();
    const navigate = useNavigate();
    const [evaluation, setEvaluation] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [expandedBlocks, setExpandedBlocks] = useState({});

    useEffect(() => {
        const fetchEvaluation = async () => {
            try {
                setLoading(true);
                const data = await getEvaluation(id);
                setEvaluation(data);
            } catch (err) {
                setError(err.message || 'Failed to load evaluation');
            } finally {
                setLoading(false);
            }
        };
        fetchEvaluation();
    }, [id]);

    const toggleBlock = (key) => {
        setExpandedBlocks((prev) => ({ ...prev, [key]: !prev[key] }));
    };

    if (loading) {
        return (
            <div className="flex items-center justify-center min-h-[60vh]">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2" style={{ borderColor: 'var(--text-primary)' }} />
            </div>
        );
    }

    if (error) {
        return (
            <div className="max-w-3xl mx-auto px-6 py-12">
                <div className="rounded-xl border p-6 text-center" style={{ borderColor: 'var(--border-subtle)', backgroundColor: 'var(--bg-elevated)' }}>
                    <p className="text-red-600 font-medium">{error}</p>
                    <button onClick={() => navigate(-1)} className="mt-4 text-sm underline" style={{ color: 'var(--text-muted)' }}>Go Back</button>
                </div>
            </div>
        );
    }

    const BLOCK_KEYS = { A: 'block_a', B: 'block_b', C: 'block_c', D: 'block_d', E: 'block_e', F: 'block_f', G: 'block_g' };
    const overallScore = evaluation?.overall_score ?? 0;
    const atsScore = evaluation?.ats_score ?? 0;
    const archetype = evaluation?.archetype || 'Unknown';

    const renderBlockContent = (key, block) => {
        if (!block) return <p className="text-sm mt-3" style={{ color: 'var(--text-muted)' }}>No data available</p>;

        switch (key) {
            case 'A':
                return (
                    <div className="mt-3 space-y-1 text-sm" style={{ color: 'var(--text-primary)' }}>
                        <p><strong>Archetype:</strong> {block.archetype}</p>
                        <p><strong>Domain:</strong> {block.domain}</p>
                        <p><strong>Function:</strong> {block.function}</p>
                        <p><strong>Seniority:</strong> {block.seniority}</p>
                        {block.remote_policy && <p><strong>Remote:</strong> {block.remote_policy}</p>}
                        <p className="mt-2 italic">{block.one_liner}</p>
                    </div>
                );
            case 'B':
                return (
                    <div className="mt-3 space-y-2">
                        <p className="text-sm font-medium" style={{ color: 'var(--text-primary)' }}>Overall Fit: <span className="font-bold">{block.overall_fit}</span></p>
                        {block.matches?.length > 0 && (
                            <div className="space-y-1">
                                {block.matches.map((m, i) => (
                                    <div key={i} className="text-sm flex gap-2" style={{ color: 'var(--text-muted)' }}>
                                        <span className={`font-medium ${m.match_strength === 'strong' ? 'text-green-600' : m.match_strength === 'partial' ? 'text-yellow-600' : 'text-red-600'}`}>
                                            [{m.match_strength}]
                                        </span>
                                        <span>{m.requirement}</span>
                                    </div>
                                ))}
                            </div>
                        )}
                        {block.hard_blockers?.length > 0 && (
                            <div className="mt-2">
                                <p className="text-xs font-medium text-red-600">Hard Blockers:</p>
                                <ul className="text-sm text-red-500">{block.hard_blockers.map((b, i) => <li key={i}>• {b}</li>)}</ul>
                            </div>
                        )}
                    </div>
                );
            case 'C':
                return (
                    <div className="mt-3 space-y-1 text-sm" style={{ color: 'var(--text-primary)' }}>
                        <p><strong>Role Level:</strong> {block.detected_seniority}</p>
                        <p><strong>Your Level:</strong> {block.user_seniority}</p>
                        {block.mismatch && <p><strong>Mismatch:</strong> {block.mismatch}</p>}
                        <p className="mt-2">{block.positioning_strategy}</p>
                    </div>
                );
            case 'D':
                return (
                    <div className="mt-3 space-y-1 text-sm" style={{ color: 'var(--text-primary)' }}>
                        {block.salary_range && <p><strong>Salary Range:</strong> {block.salary_range}</p>}
                        {block.market_median && <p><strong>Market Median:</strong> {block.market_median}</p>}
                        {block.negotiation_leverage && <p><strong>Leverage:</strong> {block.negotiation_leverage}</p>}
                    </div>
                );
            case 'E':
                return (
                    <div className="mt-3 space-y-2">
                        {block.top_resume_changes?.length > 0 && (
                            <div>
                                <p className="text-xs font-medium mb-1" style={{ color: 'var(--text-muted)' }}>Top Resume Changes:</p>
                                <ul className="text-sm space-y-0.5" style={{ color: 'var(--text-primary)' }}>
                                    {block.top_resume_changes.map((c, i) => <li key={i}>• {c}</li>)}
                                </ul>
                            </div>
                        )}
                        {block.keyword_injection?.length > 0 && (
                            <div className="flex flex-wrap gap-1 mt-2">
                                {block.keyword_injection.map((kw, i) => (
                                    <span key={i} className="px-2 py-0.5 rounded text-xs" style={{ backgroundColor: 'rgba(74,147,219,0.1)', color: '#4a93db' }}>{kw}</span>
                                ))}
                            </div>
                        )}
                    </div>
                );
            case 'F':
                return (
                    <div className="mt-3 space-y-3">
                        {block.stories?.map((story, i) => (
                            <div key={i} className="border-l-2 pl-3 text-sm" style={{ borderColor: '#4a93db', color: 'var(--text-primary)' }}>
                                <p><strong>S:</strong> {story.situation}</p>
                                <p><strong>T:</strong> {story.task}</p>
                                <p><strong>A:</strong> {story.action}</p>
                                <p><strong>R:</strong> {story.result}</p>
                                {story.reflection && <p className="italic text-xs mt-1" style={{ color: 'var(--text-muted)' }}>💡 {story.reflection}</p>}
                            </div>
                        ))}
                    </div>
                );
            case 'G':
                return (
                    <div className="mt-3 space-y-2">
                        <LegitimacyBadge level={block.tier} />
                        <p className="text-sm mt-2" style={{ color: 'var(--text-primary)' }}>{block.recommendation}</p>
                        {block.signals?.length > 0 && (
                            <ul className="text-sm space-y-0.5 mt-2" style={{ color: 'var(--text-muted)' }}>
                                {block.signals.map((s, i) => <li key={i}>• {s.signal}: {s.assessment}</li>)}
                            </ul>
                        )}
                    </div>
                );
            default:
                return <pre className="text-xs mt-3 overflow-auto" style={{ color: 'var(--text-muted)' }}>{JSON.stringify(block, null, 2)}</pre>;
        }
    };

    return (
        <div className="max-w-3xl mx-auto px-6 py-8">
            {/* Header */}
            <button onClick={() => navigate(-1)} className="flex items-center gap-2 mb-6 text-sm font-medium" style={{ color: 'var(--text-muted)' }}>
                <ArrowLeft className="h-4 w-4" /> Back
            </button>

            <h1 className="text-2xl font-bold mb-2" style={{ color: 'var(--text-primary)' }}>
                {evaluation?.job_title || 'Job Evaluation'}
            </h1>
            <p className="text-sm mb-6" style={{ color: 'var(--text-muted)' }}>
                {evaluation?.company || ''}
            </p>

            {/* Score Overview */}
            <div className="grid grid-cols-3 gap-4 mb-8">
                <div className="rounded-xl border p-5 text-center" style={{ borderColor: 'var(--border-subtle)', backgroundColor: 'var(--bg-elevated)' }}>
                    <div className="text-4xl font-bold mb-1" style={{ color: scoreColor(overallScore) }}>{overallScore}</div>
                    <div className="text-xs font-medium" style={{ color: 'var(--text-muted)' }}>Overall Score</div>
                </div>
                <div className="rounded-xl border p-5" style={{ borderColor: 'var(--border-subtle)', backgroundColor: 'var(--bg-elevated)' }}>
                    <div className="text-xs font-medium mb-2" style={{ color: 'var(--text-muted)' }}>ATS Score</div>
                    <div className="w-full bg-gray-200 rounded-full h-3">
                        <div className="h-3 rounded-full transition-all" style={{ width: `${atsScore}%`, backgroundColor: scoreColor(atsScore / 20) }} />
                    </div>
                    <div className="text-sm font-semibold mt-1" style={{ color: 'var(--text-primary)' }}>{atsScore}%</div>
                </div>
                <div className="rounded-xl border p-5 flex flex-col items-center justify-center" style={{ borderColor: 'var(--border-subtle)', backgroundColor: 'var(--bg-elevated)' }}>
                    <div className="text-xs font-medium mb-2" style={{ color: 'var(--text-muted)' }}>Archetype</div>
                    <span className="px-3 py-1 rounded-full text-sm font-medium" style={{ backgroundColor: 'rgba(74, 147, 219, 0.1)', color: 'var(--text-primary)' }}>
                        {archetype}
                    </span>
                </div>
            </div>

            {/* Evaluation Blocks */}
            <div className="space-y-3">
                {Object.entries(BLOCK_LABELS).map(([key, label]) => {
                    const blockKey = BLOCK_KEYS[key];
                    const block = evaluation?.[blockKey];
                    const isExpanded = expandedBlocks[key];
                    return (
                        <div key={key} className="rounded-xl border overflow-hidden" style={{ borderColor: 'var(--border-subtle)' }}>
                            <button
                                onClick={() => toggleBlock(key)}
                                className="w-full flex items-center justify-between p-4 text-left transition-colors hover:bg-gray-50"
                            >
                                <div className="flex items-center gap-3">
                                    <span className="flex items-center justify-center w-7 h-7 rounded-full text-xs font-bold text-white" style={{ backgroundColor: 'var(--text-primary)' }}>
                                        {key}
                                    </span>
                                    <span className="font-medium text-sm" style={{ color: 'var(--text-primary)' }}>{label}</span>
                                    {!block && <span className="text-xs" style={{ color: 'var(--text-muted)' }}>(no data)</span>}
                                </div>
                                {isExpanded ? <ChevronUp className="h-4 w-4" style={{ color: 'var(--text-muted)' }} /> : <ChevronDown className="h-4 w-4" style={{ color: 'var(--text-muted)' }} />}
                            </button>
                            {isExpanded && (
                                <div className="px-4 pb-4 border-t" style={{ borderColor: 'var(--border-subtle)' }}>
                                    {renderBlockContent(key, block)}
                                </div>
                            )}
                        </div>
                    );
                })}
            </div>
        </div>
    );
};

export default EvaluationDetailPage;
