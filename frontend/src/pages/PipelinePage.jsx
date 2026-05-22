import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus, Play, Loader2, Upload } from 'lucide-react';
import { listPipelineItems, addBulkPipelineItems, evaluatePipelineItem } from '../api/pipeline';

const STATUS_STYLES = {
    PENDING: { bg: '#f3f4f6', color: '#6b7280', label: 'Pending' },
    EVALUATING: { bg: '#dbeafe', color: '#2563eb', label: 'Evaluating' },
    EVALUATED: { bg: '#dcfce7', color: '#16a34a', label: 'Evaluated' },
    SKIPPED: { bg: '#fee2e2', color: '#dc2626', label: 'Skipped' },
};

const StatusPill = ({ status }) => {
    const s = STATUS_STYLES[status] || STATUS_STYLES.PENDING;
    return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium" style={{ backgroundColor: s.bg, color: s.color }}>
            {s.label}
        </span>
    );
};

const PipelinePage = () => {
    const navigate = useNavigate();
    const [items, setItems] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [urls, setUrls] = useState('');
    const [adding, setAdding] = useState(false);
    const [evaluatingId, setEvaluatingId] = useState(null);
    const [resumeFiles, setResumeFiles] = useState({});
    const fileInputRefs = useRef({});

    const fetchItems = async () => {
        try {
            setLoading(true);
            const data = await listPipelineItems();
            setItems(Array.isArray(data) ? data : data?.items || []);
        } catch (err) {
            setError(err.message || 'Failed to load pipeline');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => { fetchItems(); }, []);

    const handleAdd = async () => {
        const urlList = urls.split('\n').map((u) => u.trim()).filter(Boolean);
        if (urlList.length === 0) return;
        try {
            setAdding(true);
            await addBulkPipelineItems(urlList.map((url) => ({ url })));
            setUrls('');
            await fetchItems();
        } catch (err) {
            setError(err.message || 'Failed to add items');
        } finally {
            setAdding(false);
        }
    };

    const handleEvaluate = async (id) => {
        try {
            setEvaluatingId(id);
            const file = resumeFiles[id] || null;
            const result = await evaluatePipelineItem(id, file);
            setResumeFiles((prev) => { const n = { ...prev }; delete n[id]; return n; });
            await fetchItems();
            if (result?.evaluation_id) {
                navigate(`/evaluate/${result.evaluation_id}`);
            }
        } catch (err) {
            setError(err.message || 'Evaluation failed');
        } finally {
            setEvaluatingId(null);
        }
    };

    const handleResumeSelect = (itemId, file) => {
        setResumeFiles((prev) => ({ ...prev, [itemId]: file }));
    };

    return (
        <div className="max-w-4xl mx-auto px-6 py-8">
            <div className="flex items-center justify-between mb-6">
                <h1 className="text-2xl font-bold" style={{ color: 'var(--text-primary)' }}>Job Evaluator</h1>
                <div className="group relative">
                    <button className="flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-blue-50 text-blue-600 text-xs font-semibold hover:bg-blue-100 transition-colors">
                        <span className="w-4 h-4 rounded-full bg-blue-600 text-white flex items-center justify-center text-[10px]">?</span>
                        What is STAR+R?
                    </button>
                    <div className="absolute right-0 top-full mt-2 w-64 p-4 bg-white border border-blue-100 rounded-xl shadow-xl opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-20">
                        <p className="text-xs font-bold text-blue-600 mb-2 uppercase tracking-wider">The STAR+R Method</p>
                        <ul className="space-y-2 text-xs text-[var(--text-secondary)]">
                            <li><span className="font-bold text-blue-600">S</span>ituation: Context of the scenario</li>
                            <li><span className="font-bold text-blue-600">T</span>ask: The challenge or goal</li>
                            <li><span className="font-bold text-blue-600">A</span>ction: What you specifically did</li>
                            <li><span className="font-bold text-blue-600">R</span>esult: The outcome or impact</li>
                            <li><span className="font-bold text-blue-600">+R</span>eflection: Key learnings or growth</li>
                        </ul>
                    </div>
                </div>
            </div>

            {/* Add URLs */}
            <div className="rounded-xl border p-5 mb-8" style={{ borderColor: 'var(--border-subtle)', backgroundColor: 'var(--bg-elevated)' }}>
                <label className="block text-sm font-medium mb-2" style={{ color: 'var(--text-primary)' }}>Add Job URLs</label>
                <textarea
                    value={urls}
                    onChange={(e) => setUrls(e.target.value)}
                    placeholder="Paste job URLs here, one per line..."
                    rows={4}
                    className="w-full rounded-lg border p-3 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-emerald-500/30"
                    style={{ borderColor: 'var(--border-subtle)', color: 'var(--text-primary)' }}
                />
                <button
                    onClick={handleAdd}
                    disabled={adding || !urls.trim()}
                    className="mt-3 inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-white transition-colors disabled:opacity-50"
                    style={{ backgroundColor: '#4a93db' }}
                >
                    {adding ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
                    Add to Evaluator
                </button>
            </div>

            {error && (
                <div className="mb-4 p-3 rounded-lg text-sm text-red-700 bg-red-50 border border-red-200">
                    {error}
                </div>
            )}

            {/* Pipeline Items */}
            {loading ? (
                <div className="flex items-center justify-center py-12">
                    <Loader2 className="h-6 w-6 animate-spin" style={{ color: 'var(--text-muted)' }} />
                </div>
            ) : items.length === 0 ? (
                <div className="text-center py-12 rounded-xl border" style={{ borderColor: 'var(--border-subtle)', backgroundColor: 'var(--bg-elevated)' }}>
                    <p className="text-sm" style={{ color: 'var(--text-muted)' }}>No items in pipeline. Add some job URLs above.</p>
                </div>
            ) : (
                <div className="space-y-3">
                    {items.map((item) => (
                        <div key={item.id} className="flex items-center justify-between rounded-xl border p-4 transition-colors hover:bg-gray-50" style={{ borderColor: 'var(--border-subtle)' }}>
                            <div className="flex-1 min-w-0 mr-4">
                                <p className="text-sm font-medium truncate" style={{ color: 'var(--text-primary)' }}>
                                    {item.role_title || item.url || `Item #${item.id}`}
                                </p>
                                {item.company_name && <p className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>{item.company_name}</p>}
                                {item.url && <p className="text-xs mt-0.5 truncate" style={{ color: 'var(--text-muted)' }}>{item.url}</p>}
                            </div>
                            <div className="flex items-center gap-3 flex-shrink-0">
                                <StatusPill status={item.status} />
                                {(item.status === 'PENDING' || item.status === 'SKIPPED') && (
                                    <div className="flex items-center gap-2">
                                        <input
                                            type="file"
                                            accept=".pdf,.doc,.docx,.txt"
                                            className="hidden"
                                            ref={(el) => { if (el) fileInputRefs.current[item.id] = el; }}
                                            onChange={(e) => handleResumeSelect(item.id, e.target.files[0])}
                                        />
                                        <button
                                            onClick={() => fileInputRefs.current[item.id]?.click()}
                                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-colors"
                                            style={{ borderColor: resumeFiles[item.id] ? '#16a34a' : 'var(--border-subtle)', color: resumeFiles[item.id] ? '#16a34a' : 'var(--text-muted)' }}
                                            title={resumeFiles[item.id] ? resumeFiles[item.id].name : 'Upload resume for this evaluation'}
                                        >
                                            <Upload className="h-3.5 w-3.5" />
                                            {resumeFiles[item.id] ? 'Resume ✓' : 'Resume'}
                                        </button>
                                        <button
                                            onClick={() => handleEvaluate(item.id)}
                                            disabled={evaluatingId === item.id}
                                            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-white transition-colors disabled:opacity-50"
                                            style={{ backgroundColor: '#4a93db' }}
                                        >
                                            {evaluatingId === item.id ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
                                            Evaluate
                                        </button>
                                    </div>
                                )}
                                {item.status === 'EVALUATED' && item.evaluation_id && (
                                    <button
                                        onClick={() => navigate(`/evaluate/${item.evaluation_id}`)}
                                        className="text-xs font-medium underline"
                                        style={{ color: '#4a93db' }}
                                    >
                                        View
                                    </button>
                                )}
                            </div>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
};

export default PipelinePage;
