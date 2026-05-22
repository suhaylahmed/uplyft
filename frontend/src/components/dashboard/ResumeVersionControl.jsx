import React, { useState } from 'react';

/**
 * Resume Version Control Component
 * Timeline view of resume versions with compare, rollback, download actions
 */
const ResumeVersionControl = ({ versions, onCompare, onRollback, onDownload, onRename, onDelete }) => {
    const [selectedVersions, setSelectedVersions] = useState([]);

    const handleVersionSelect = (versionId) => {
        if (selectedVersions.includes(versionId)) {
            setSelectedVersions(selectedVersions.filter(id => id !== versionId));
        } else if (selectedVersions.length < 2) {
            setSelectedVersions([...selectedVersions, versionId]);
        } else {
            // Replace the oldest selection
            setSelectedVersions([selectedVersions[1], versionId]);
        }
    };

    const handleCompare = () => {
        if (selectedVersions.length === 2 && onCompare) {
            onCompare(selectedVersions[0], selectedVersions[1]);
        }
    };

    // Get tag color
    const getTagColor = (tag) => {
        switch (tag?.toLowerCase()) {
            case 'current':
                return 'bg-[var(--accent-green)]/15 text-[var(--accent-green)] border-[var(--accent-green)]/30';
            case 'favorite':
                return 'bg-yellow-100 text-yellow-700 border-yellow-200';
            case 'archived':
                return 'bg-[var(--bg-elevated)] text-[var(--text-secondary)] border-[var(--border-subtle)]';
            default:
                return 'bg-[var(--accent-deep)]/15 text-[var(--accent-deep)] border-[var(--accent-deep)]/30';
        }
    };

    // Format relative time
    const getRelativeTime = (dateString) => {
        const date = new Date(dateString);
        const now = new Date();
        const diffMs = now - date;
        const diffMins = Math.floor(diffMs / 60000);
        const diffHours = Math.floor(diffMs / 3600000);
        const diffDays = Math.floor(diffMs / 86400000);

        if (diffMins < 60) return `${diffMins} min ago`;
        if (diffHours < 24) return `${diffHours} hr ago`;
        if (diffDays < 7) return `${diffDays} days ago`;
        return date.toLocaleDateString();
    };

    return (
        <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-6">
            <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-semibold text-[var(--text-primary)]">Resume Versions</h2>
                
                {/* Compare button */}
                {selectedVersions.length === 2 && (
                    <button
                        onClick={handleCompare}
                        className="px-4 py-2 bg-[var(--accent-deep)]/10 text-[var(--accent-deep)] rounded-lg text-sm font-medium hover:bg-[var(--accent-deep)]/20 transition-colors"
                    >
                        Compare Selected
                    </button>
                )}
            </div>

            {versions && versions.length > 0 ? (
                <div className="relative">
                    {/* Timeline line */}
                    <div className="absolute top-8 left-0 right-0 h-0.5 bg-[var(--bg-elevated)]" />
                    
                    {/* Versions */}
                    <div className="flex gap-4 overflow-x-auto pb-4 scrollbar-hide">
                        {versions.map((version, index) => {
                            const isSelected = selectedVersions.includes(version.id);
                            const isCurrent = version.tag === 'current';
                            
                            return (
                                <div
                                    key={version.id}
                                    className={`flex-shrink-0 w-48 relative ${isSelected ? 'z-10' : ''}`}
                                >
                                    {/* Timeline node */}
                                    <div className="flex justify-center mb-4">
                                        <button
                                            onClick={() => handleVersionSelect(version.id)}
                                            className={`w-4 h-4 rounded-full border-2 transition-all ${
                                                isSelected
                                                    ? 'bg-[var(--accent-primary)] border-[var(--accent-primary)] scale-125'
                                                    : isCurrent
                                                        ? 'bg-[var(--accent-green)] border-[var(--accent-green)]'
                                                        : 'bg-[var(--bg-secondary)] border-[var(--border-subtle)] hover:border-[var(--accent-primary)]'
                                            }`}
                                        />
                                    </div>

                                    {/* Version card */}
                                    <div
                                        className={`border rounded-xl p-4 transition-all ${
                                            isSelected
                                                ? 'border-[var(--accent-deep)]/50 bg-[var(--accent-deep)]/10'
                                                : isCurrent
                                                    ? 'border-[var(--accent-green)]/30'
                                                    : 'border-[var(--border-subtle)] hover:border-[var(--border-active)]'
                                        }`}
                                    >
                                        {/* Tag */}
                                        {version.tag && (
                                            <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium border mb-2 ${getTagColor(version.tag)}`}>
                                                {version.tag}
                                            </span>
                                        )}

                                        {/* Version name */}
                                        <h3 className="font-semibold text-[var(--text-primary)] text-sm mb-1 truncate">
                                            {version.name}
                                        </h3>

                                        {/* Job target */}
                                        {version.jobTarget && (
                                            <p className="text-xs text-[var(--text-secondary)] mb-2 truncate">
                                                {version.jobTarget}
                                            </p>
                                        )}

                                        {/* Timestamp */}
                                        <p className="text-xs text-[var(--text-muted)]">
                                            {getRelativeTime(version.createdAt)}
                                        </p>

                                        {/* Actions */}
                                        <div className="flex items-center gap-2 mt-3 pt-3 border-t border-[var(--border-subtle)]">
                                            <button
                                                onClick={() => onDownload?.(version.id)}
                                                className="p-1.5 text-[var(--text-muted)] hover:text-[var(--text-secondary)] transition-colors"
                                                title="Download"
                                            >
                                                <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                                                </svg>
                                            </button>
                                            <button
                                                onClick={() => onRename?.(version.id)}
                                                className="p-1.5 text-[var(--text-muted)] hover:text-[var(--text-secondary)] transition-colors"
                                                title="Rename"
                                            >
                                                <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                                                </svg>
                                            </button>
                                            {!isCurrent && (
                                                <button
                                                    onClick={() => onRollback?.(version.id)}
                                                    className="p-1.5 text-[var(--text-muted)] hover:text-[var(--accent-deep)] transition-colors"
                                                    title="Rollback"
                                                >
                                                    <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 10h10a8 8 0 018 8v2M3 10l6 6m-6-6l6-6" />
                                                    </svg>
                                                </button>
                                            )}
                                            <button
                                                onClick={() => onDelete?.(version.id)}
                                                className="p-1.5 text-[var(--text-muted)] hover:text-red-500 transition-colors ml-auto"
                                                title="Delete"
                                            >
                                                <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                                                </svg>
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            );
                        })}

                        {/* Add new version button */}
                        <div className="flex-shrink-0 w-48 relative">
                            <div className="flex justify-center mb-4">
                                <div className="w-4 h-4 rounded-full border-2 border-dashed border-[var(--border-subtle)]" />
                            </div>
                            <button className="w-full border-2 border-dashed border-[var(--border-subtle)] rounded-xl p-4 hover:border-[var(--accent-primary)] hover:bg-[var(--accent-deep)]/10 transition-all text-center">
                                <span className="text-2xl text-[var(--text-muted)]">+</span>
                                <p className="text-sm text-[var(--text-secondary)] mt-2">New Version</p>
                            </button>
                        </div>
                    </div>
                </div>
            ) : (
                <div className="text-center py-12">
                    <div className="w-16 h-16 mx-auto mb-4 bg-[var(--bg-elevated)] rounded-full flex items-center justify-center">
                        <svg xmlns="http://www.w3.org/2000/svg" className="h-8 w-8 text-[var(--text-muted)]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                        </svg>
                    </div>
                    <p className="text-[var(--text-primary)] font-medium mb-1">No versions yet</p>
                    <p className="text-sm text-[var(--text-secondary)] mb-4">
                        Start tailoring to create your first version
                    </p>
                    <a
                        href="/tailor-resume"
                        className="inline-flex items-center gap-2 px-4 py-2 bg-[var(--accent-deep)]/10 text-[var(--accent-deep)] rounded-lg text-sm font-medium hover:bg-[var(--accent-deep)]/20 transition-colors"
                    >
                        Tailor Resume
                        <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m4-4H3" />
                        </svg>
                    </a>
                </div>
            )}
        </div>
    );
};

export default ResumeVersionControl;