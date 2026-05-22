import React, { useState, useEffect } from 'react';
import { Star, Plus, Search, X, Trash2, Edit2, Loader2 } from 'lucide-react';
import { listStories, createStory, updateStory, deleteStory } from '../api/interviewPrep';

const EMPTY_STORY = { situation: '', task: '', action: '', result: '', reflection: '', tags: '' };

const StoryBankPage = () => {
    const [stories, setStories] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [search, setSearch] = useState('');
    const [tagFilter, setTagFilter] = useState('');
    const [expandedId, setExpandedId] = useState(null);
    const [modalOpen, setModalOpen] = useState(false);
    const [editingStory, setEditingStory] = useState(null);
    const [form, setForm] = useState(EMPTY_STORY);
    const [saving, setSaving] = useState(false);
    const [deleteConfirm, setDeleteConfirm] = useState(null);

    const fetchStories = async () => {
        try {
            setLoading(true);
            const data = await listStories();
            setStories(Array.isArray(data) ? data : data?.stories || []);
        } catch (err) {
            setError(err.message || 'Failed to load stories');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => { fetchStories(); }, []);

    const allTags = [...new Set(stories.flatMap((s) => s.tags || []))];

    const filtered = stories.filter((s) => {
        const matchesSearch = !search || [s.situation, s.task, s.action, s.result, s.reflection]
            .filter(Boolean).join(' ').toLowerCase().includes(search.toLowerCase());
        const matchesTag = !tagFilter || (s.tags || []).includes(tagFilter);
        return matchesSearch && matchesTag;
    });

    const openAdd = () => {
        setEditingStory(null);
        setForm(EMPTY_STORY);
        setModalOpen(true);
    };

    const openEdit = (story) => {
        setEditingStory(story);
        setForm({
            situation: story.situation || '',
            task: story.task || '',
            action: story.action || '',
            result: story.result || '',
            reflection: story.reflection || '',
            tags: (story.tags || []).join(', '),
        });
        setModalOpen(true);
    };

    const handleSave = async () => {
        try {
            setSaving(true);
            const payload = {
                ...form,
                tags: form.tags.split(',').map((t) => t.trim()).filter(Boolean),
            };
            if (editingStory) {
                await updateStory(editingStory.id, payload);
            } else {
                await createStory(payload);
            }
            setModalOpen(false);
            await fetchStories();
        } catch (err) {
            setError(err.message || 'Failed to save story');
        } finally {
            setSaving(false);
        }
    };

    const handleDelete = async (id) => {
        try {
            await deleteStory(id);
            setDeleteConfirm(null);
            setExpandedId(null);
            await fetchStories();
        } catch (err) {
            setError(err.message || 'Failed to delete story');
        }
    };

    const toggleFavorite = async (story) => {
        try {
            await updateStory(story.id, { is_favorite: !story.is_favorite });
            await fetchStories();
        } catch {
            // silently fail
        }
    };

    return (
        <div className="max-w-5xl mx-auto px-6 py-8">
            <div className="flex items-center justify-between mb-6">
                <h1 className="text-2xl font-bold" style={{ color: 'var(--text-primary)' }}>Story Bank</h1>
                <button onClick={openAdd} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium text-white" style={{ backgroundColor: '#1e8c78' }}>
                    <Plus className="h-4 w-4" /> Add Story
                </button>
            </div>

            {/* Filters */}
            <div className="flex flex-wrap gap-3 mb-6">
                <div className="relative flex-1 min-w-[200px]">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4" style={{ color: 'var(--text-muted)' }} />
                    <input
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        placeholder="Search stories..."
                        className="w-full pl-9 pr-3 py-2 rounded-lg border text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/30"
                        style={{ borderColor: 'var(--border-subtle)', color: 'var(--text-primary)' }}
                    />
                </div>
                {allTags.length > 0 && (
                    <select
                        value={tagFilter}
                        onChange={(e) => setTagFilter(e.target.value)}
                        className="rounded-lg border px-3 py-2 text-sm focus:outline-none"
                        style={{ borderColor: 'var(--border-subtle)', color: 'var(--text-primary)' }}
                    >
                        <option value="">All Tags</option>
                        {allTags.map((tag) => <option key={tag} value={tag}>{tag}</option>)}
                    </select>
                )}
            </div>

            {error && (
                <div className="mb-4 p-3 rounded-lg text-sm text-red-700 bg-red-50 border border-red-200">{error}</div>
            )}

            {/* Stories Grid */}
            {loading ? (
                <div className="flex items-center justify-center py-12">
                    <Loader2 className="h-6 w-6 animate-spin" style={{ color: 'var(--text-muted)' }} />
                </div>
            ) : filtered.length === 0 ? (
                <div className="text-center py-12 rounded-xl border" style={{ borderColor: 'var(--border-subtle)', backgroundColor: 'var(--bg-elevated)' }}>
                    <p className="text-sm" style={{ color: 'var(--text-muted)' }}>No stories found. Add your first STAR+R story!</p>
                </div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {filtered.map((story) => (
                        <div
                            key={story.id}
                            className="rounded-xl border p-4 transition-colors hover:bg-gray-50 cursor-pointer"
                            style={{ borderColor: 'var(--border-subtle)' }}
                            onClick={() => setExpandedId(expandedId === story.id ? null : story.id)}
                        >
                            <div className="flex items-start justify-between mb-2">
                                <p className="text-sm font-medium line-clamp-2" style={{ color: 'var(--text-primary)' }}>
                                    {story.situation || 'Untitled Story'}
                                </p>
                                <button
                                    onClick={(e) => { e.stopPropagation(); toggleFavorite(story); }}
                                    className="flex-shrink-0 ml-2"
                                >
                                    <Star className={`h-4 w-4 ${story.is_favorite ? 'fill-yellow-400 text-yellow-400' : ''}`} style={{ color: story.is_favorite ? undefined : 'var(--text-muted)' }} />
                                </button>
                            </div>
                            {(story.tags || []).length > 0 && (
                                <div className="flex flex-wrap gap-1 mb-2">
                                    {story.tags.map((tag) => (
                                        <span key={tag} className="px-2 py-0.5 rounded-full text-xs" style={{ backgroundColor: 'rgba(30,140,120,0.1)', color: 'var(--text-primary)' }}>
                                            {tag}
                                        </span>
                                    ))}
                                </div>
                            )}

                            {/* Expanded STAR+R View */}
                            {expandedId === story.id && (
                                <div className="mt-3 pt-3 border-t space-y-2" style={{ borderColor: 'var(--border-subtle)' }}>
                                    {['Situation', 'Task', 'Action', 'Result', 'Reflection'].map((label) => {
                                        const key = label.toLowerCase();
                                        return story[key] ? (
                                            <div key={key}>
                                                <span className="text-xs font-semibold" style={{ color: '#1e8c78' }}>{label}</span>
                                                <p className="text-sm mt-0.5" style={{ color: 'var(--text-primary)' }}>{story[key]}</p>
                                            </div>
                                        ) : null;
                                    })}
                                    <div className="flex gap-2 pt-2">
                                        <button onClick={(e) => { e.stopPropagation(); openEdit(story); }} className="inline-flex items-center gap-1 text-xs font-medium" style={{ color: '#1e8c78' }}>
                                            <Edit2 className="h-3.5 w-3.5" /> Edit
                                        </button>
                                        {deleteConfirm === story.id ? (
                                            <span className="inline-flex items-center gap-2 text-xs">
                                                <span style={{ color: 'var(--text-muted)' }}>Delete?</span>
                                                <button onClick={(e) => { e.stopPropagation(); handleDelete(story.id); }} className="text-red-600 font-medium">Yes</button>
                                                <button onClick={(e) => { e.stopPropagation(); setDeleteConfirm(null); }} className="font-medium" style={{ color: 'var(--text-muted)' }}>No</button>
                                            </span>
                                        ) : (
                                            <button onClick={(e) => { e.stopPropagation(); setDeleteConfirm(story.id); }} className="inline-flex items-center gap-1 text-xs font-medium text-red-600">
                                                <Trash2 className="h-3.5 w-3.5" /> Delete
                                            </button>
                                        )}
                                    </div>
                                </div>
                            )}
                        </div>
                    ))}
                </div>
            )}

            {/* Add/Edit Modal */}
            {modalOpen && (
                <div className="fixed inset-0 z-50 flex items-start justify-center bg-black/50 p-4 overflow-y-auto pt-8">
                    <div className="bg-white rounded-2xl shadow-xl w-full max-w-lg overflow-y-auto">
                        <div className="flex items-center justify-between p-5 border-b" style={{ borderColor: 'var(--border-subtle)' }}>
                            <h2 className="text-lg font-bold" style={{ color: 'var(--text-primary)' }}>
                                {editingStory ? 'Edit Story' : 'New Story'}
                            </h2>
                            <button onClick={() => setModalOpen(false)}>
                                <X className="h-5 w-5" style={{ color: 'var(--text-muted)' }} />
                            </button>
                        </div>
                        <div className="p-5 space-y-4">
                            {['Situation', 'Task', 'Action', 'Result', 'Reflection'].map((label) => {
                                const key = label.toLowerCase();
                                return (
                                    <div key={key}>
                                        <label className="block text-sm font-medium mb-1" style={{ color: 'var(--text-primary)' }}>{label}</label>
                                        <textarea
                                            value={form[key]}
                                            onChange={(e) => setForm((f) => ({ ...f, [key]: e.target.value }))}
                                            rows={3}
                                            className="w-full rounded-lg border p-3 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-emerald-500/30"
                                            style={{ borderColor: 'var(--border-subtle)', color: 'var(--text-primary)' }}
                                        />
                                    </div>
                                );
                            })}
                            <div>
                                <label className="block text-sm font-medium mb-1" style={{ color: 'var(--text-primary)' }}>Tags</label>
                                <input
                                    value={form.tags}
                                    onChange={(e) => setForm((f) => ({ ...f, tags: e.target.value }))}
                                    placeholder="leadership, problem-solving, teamwork"
                                    className="w-full rounded-lg border p-3 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/30"
                                    style={{ borderColor: 'var(--border-subtle)', color: 'var(--text-primary)' }}
                                />
                                <p className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>Comma-separated</p>
                            </div>
                        </div>
                        <div className="flex justify-end gap-3 p-5 border-t" style={{ borderColor: 'var(--border-subtle)' }}>
                            <button onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-lg text-sm font-medium border" style={{ borderColor: 'var(--border-subtle)', color: 'var(--text-muted)' }}>
                                Cancel
                            </button>
                            <button
                                onClick={handleSave}
                                disabled={saving || !form.situation.trim()}
                                className="px-4 py-2 rounded-lg text-sm font-medium text-white disabled:opacity-50"
                                style={{ backgroundColor: '#1e8c78' }}
                            >
                                {saving ? 'Saving...' : editingStory ? 'Update' : 'Create'}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

export default StoryBankPage;
