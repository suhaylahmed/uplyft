import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getUserDocuments, getDocumentDownloadUrl } from '../../api/dashboard';
import { FileText, Download, Upload, Loader2 } from 'lucide-react';

const TYPE_BADGE = {
    original: { label: 'Original', bg: 'rgba(74,147,219,0.1)', color: '#4a93db' },
    enhanced: { label: 'Enhanced', bg: 'rgba(16,185,129,0.1)', color: '#059669' },
};

const GeneratedResumes = () => {
    const [documents, setDocuments] = useState([]);
    const [loading, setLoading] = useState(true);
    const [downloadingId, setDownloadingId] = useState(null);
    const navigate = useNavigate();

    useEffect(() => {
        const fetchDocs = async () => {
            try {
                const data = await getUserDocuments();
                setDocuments(data.documents || []);
            } catch {
                // silently fail
            } finally {
                setLoading(false);
            }
        };
        fetchDocs();
    }, []);

    const handleDownload = async (doc) => {
        // First try the signed URL endpoint for secure download
        if (doc.id) {
            setDownloadingId(doc.id);
            try {
                const data = await getDocumentDownloadUrl(doc.id);
                if (data.download_url) {
                    // Create a temporary link and trigger download
                    const link = document.createElement('a');
                    link.href = data.download_url;
                    link.target = '_blank';
                    link.rel = 'noopener noreferrer';
                    link.setAttribute('download', doc.originalFilename || doc.name || 'resume.pdf');
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                    return;
                }
            } catch (err) {
                console.warn('Signed URL download failed, falling back:', err);
            } finally {
                setDownloadingId(null);
            }
        }
        // Fallback to direct filePath
        if (doc.filePath) {
            window.open(doc.filePath, '_blank', 'noopener,noreferrer');
        }
    };

    const formatDate = (dateStr) => {
        try {
            return new Date(dateStr).toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
        } catch {
            return '';
        }
    };

    if (loading) {
        return (
            <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-4">
                <h2 className="text-xs font-semibold text-[var(--text-primary)] mb-3">My Resumes</h2>
                <div className="animate-pulse space-y-2">
                    <div className="h-10 bg-[var(--bg-elevated)] rounded-lg" />
                    <div className="h-10 bg-[var(--bg-elevated)] rounded-lg" />
                </div>
            </div>
        );
    }

    if (documents.length === 0) {
        return (
            <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-4 flex flex-col items-center justify-center min-h-[120px] gap-2">
                <Upload className="w-5 h-5 text-[var(--text-muted)]" />
                <p className="text-[10px] text-[var(--text-muted)] text-center">
                    Resumes you upload and enhance will appear here
                </p>
                <button
                    onClick={() => navigate('/enhance-resume')}
                    className="text-[10px] font-medium text-[var(--accent-primary)] hover:underline"
                >
                    Enhance your first resume →
                </button>
            </div>
        );
    }

    return (
        <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-4">
            <div className="flex justify-between items-center mb-3">
                <h2 className="text-xs font-semibold text-[var(--text-primary)]">My Resumes</h2>
                <button
                    onClick={() => navigate('/enhance-resume')}
                    className="text-[9px] text-[var(--accent-primary)] hover:text-[var(--accent-deep)] transition-colors"
                >
                    + New →
                </button>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 max-h-[280px] overflow-y-auto pr-1" style={{ scrollbarWidth: 'thin', scrollbarColor: '#cbd5e1 transparent' }}>
                {documents.map((doc, i) => {
                    const badge = TYPE_BADGE[doc.type] || TYPE_BADGE.original;
                    const isDownloading = downloadingId === doc.id;
                    return (
                        <div
                            key={doc.id || i}
                            className="flex justify-between items-center p-2 bg-[var(--bg-elevated)] rounded-lg text-[10px]"
                        >
                            <div className="flex gap-2 items-center min-w-0">
                                <FileText className="w-4 h-4 shrink-0" style={{ color: badge.color }} />
                                <div className="min-w-0">
                                    <div className="font-semibold text-[var(--text-primary)] truncate">
                                        {doc.originalFilename || doc.name || 'Resume'}
                                    </div>
                                    <div className="flex items-center gap-1.5 mt-0.5">
                                        <span
                                            className="px-1.5 py-px rounded-full text-[8px] font-semibold"
                                            style={{ background: badge.bg, color: badge.color }}
                                        >
                                            {badge.label}
                                        </span>
                                        <span className="text-[8px] text-[var(--text-muted)]">
                                            {formatDate(doc.createdAt)}
                                        </span>
                                    </div>
                                </div>
                            </div>
                            <button
                                onClick={() => handleDownload(doc)}
                                disabled={isDownloading}
                                className="shrink-0 ml-2 flex items-center gap-0.5 px-2 py-1 rounded-md text-[8px] font-medium transition-colors disabled:opacity-50"
                                style={{ background: 'rgba(74,147,219,0.08)', color: 'var(--accent-primary)' }}
                                title="Download PDF"
                            >
                                {isDownloading ? (
                                    <Loader2 className="w-2.5 h-2.5 animate-spin" />
                                ) : (
                                    <Download className="w-2.5 h-2.5" />
                                )}
                                PDF
                            </button>
                        </div>
                    );
                })}
            </div>
        </div>
    );
};

export default GeneratedResumes;
