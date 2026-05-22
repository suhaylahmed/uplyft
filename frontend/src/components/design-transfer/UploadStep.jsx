import React, { useState, useRef } from 'react';
import { Upload, FileText, Image, X, Sparkles } from 'lucide-react';

/**
 * UploadStep — Drag & drop zones for source resume + target design
 */
const UploadStep = ({ onStart }) => {
    const [sourceFile, setSourceFile] = useState(null);
    const [designFile, setDesignFile] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const sourceRef = useRef(null);
    const designRef = useRef(null);

    const SOURCE_TYPES = ['.pdf', '.docx', '.doc'];
    const DESIGN_TYPES = ['.pdf', '.jpg', '.jpeg', '.png'];

    const handleDrop = (setter, validTypes) => (e) => {
        e.preventDefault();
        const file = e.dataTransfer.files[0];
        if (file && validTypes.some(t => file.name.toLowerCase().endsWith(t))) {
            setter(file);
            setError('');
        } else {
            setError(`Invalid file type. Accepted: ${validTypes.join(', ')}`);
        }
    };

    const handleFileSelect = (setter, validTypes) => (e) => {
        const file = e.target.files[0];
        if (file && validTypes.some(t => file.name.toLowerCase().endsWith(t))) {
            setter(file);
            setError('');
        } else if (file) {
            setError(`Invalid file type. Accepted: ${validTypes.join(', ')}`);
        }
    };

    const handleSubmit = async () => {
        if (!sourceFile || !designFile) return;
        setLoading(true);
        setError('');
        try {
            await onStart(sourceFile, designFile);
        } catch (err) {
            setError(err.message || 'Failed to start. Please try again.');
            setLoading(false);
        }
    };

    const preventDefault = (e) => e.preventDefault();

    return (
        <div className="max-w-4xl mx-auto px-4 py-12 animate-fade-up">
            {/* Title */}
            <div className="text-center mb-10">
                <h2 className="text-3xl font-bold text-[var(--text-primary)] mb-3">
                    Design-Matched Resume
                </h2>
                <p className="text-secondary text-lg max-w-2xl mx-auto">
                    Upload your resume and a design template you love. We'll merge your content
                    into that exact layout — pixel-perfect.
                </p>
            </div>

            {/* Upload Zones */}
            <div className="grid md:grid-cols-2 gap-6 mb-8">
                {/* Source Resume */}
                <div
                    className={`relative rounded-2xl border-2 border-dashed p-8 text-center transition-all duration-300 cursor-pointer group
                        ${sourceFile
                            ? 'border-[var(--border-active)] bg-[var(--bg-elevated)]/50'
                            : 'border-[var(--border-subtle)] hover:border-[var(--border-active)] hover:bg-[var(--bg-elevated)]/30 bg-[var(--bg-secondary)]'
                        }`}
                    onDragOver={preventDefault}
                    onDrop={handleDrop(setSourceFile, SOURCE_TYPES)}
                    onClick={() => sourceRef.current?.click()}
                >
                    <input
                        ref={sourceRef}
                        type="file"
                        className="hidden"
                        accept={SOURCE_TYPES.join(',')}
                        onChange={handleFileSelect(setSourceFile, SOURCE_TYPES)}
                    />
                    <div className="flex flex-col items-center gap-3">
                        <div className={`w-14 h-14 rounded-xl flex items-center justify-center transition-all
                            ${sourceFile
                                ? 'text-white'
                                : 'bg-[var(--bg-elevated)] text-[var(--text-muted)] group-hover:bg-[var(--bg-elevated)] group-hover:text-[var(--accent-primary)]'
                            }`}
                            style={sourceFile ? { background: 'linear-gradient(to bottom right, #4a93db, #2563b8)' } : {}}>
                            <FileText size={24} />
                        </div>
                        <div>
                            <p className="font-semibold text-primary text-lg mb-1">
                                {sourceFile ? sourceFile.name : 'Source Resume'}
                            </p>
                            <p className="text-sm text-secondary">
                                {sourceFile
                                    ? `${(sourceFile.size / 1024).toFixed(1)} KB`
                                    : 'PDF or DOCX — your real content'}
                            </p>
                        </div>
                        {sourceFile && (
                            <button
                                className="absolute top-3 right-3 w-7 h-7 rounded-full bg-[var(--bg-elevated)] hover:bg-red-100 flex items-center justify-center text-[var(--text-muted)] hover:text-red-500 transition-colors"
                                onClick={(e) => { e.stopPropagation(); setSourceFile(null); }}
                            >
                                <X size={14} />
                            </button>
                        )}
                    </div>
                </div>

                {/* Target Design */}
                <div
                    className={`relative rounded-2xl border-2 border-dashed p-8 text-center transition-all duration-300 cursor-pointer group
                        ${designFile
                            ? 'border-amber-400 bg-amber-50/50'
                            : 'border-[var(--border-subtle)] hover:border-amber-300 hover:bg-amber-50/30 bg-[var(--bg-secondary)]'
                        }`}
                    onDragOver={preventDefault}
                    onDrop={handleDrop(setDesignFile, DESIGN_TYPES)}
                    onClick={() => designRef.current?.click()}
                >
                    <input
                        ref={designRef}
                        type="file"
                        className="hidden"
                        accept={DESIGN_TYPES.join(',')}
                        onChange={handleFileSelect(setDesignFile, DESIGN_TYPES)}
                    />
                    <div className="flex flex-col items-center gap-3">
                        <div className={`w-14 h-14 rounded-xl flex items-center justify-center transition-all
                            ${designFile
                                ? 'text-white'
                                : 'bg-[var(--bg-elevated)] text-[var(--text-muted)] group-hover:bg-amber-100 group-hover:text-amber-500'
                            }`}
                            style={designFile ? { background: 'linear-gradient(to bottom right, #2563b8, #4a93db)' } : {}}>
                            <Image size={24} />
                        </div>
                        <div>
                            <p className="font-semibold text-primary text-lg mb-1">
                                {designFile ? designFile.name : 'Target Design'}
                            </p>
                            <p className="text-sm text-secondary">
                                {designFile
                                    ? `${(designFile.size / 1024).toFixed(1)} KB`
                                    : 'PDF, JPG, or PNG — the layout you want'}
                            </p>
                        </div>
                        {designFile && (
                            <button
                                className="absolute top-3 right-3 w-7 h-7 rounded-full bg-[var(--bg-elevated)] hover:bg-red-100 flex items-center justify-center text-[var(--text-muted)] hover:text-red-500 transition-colors"
                                onClick={(e) => { e.stopPropagation(); setDesignFile(null); }}
                            >
                                <X size={14} />
                            </button>
                        )}
                    </div>
                </div>
            </div>

            {/* Error */}
            {error && (
                <div className="mb-6 p-4 rounded-xl bg-red-50 border border-red-200 text-red-600 text-sm text-center">
                    {error}
                </div>
            )}

            {/* Generate Button */}
            <div className="text-center">
                <button
                    onClick={handleSubmit}
                    disabled={!sourceFile || !designFile || loading}
                    className={`inline-flex items-center gap-2 px-8 py-3.5 rounded-xl font-semibold text-white text-lg transition-all duration-300
                        ${(!sourceFile || !designFile || loading)
                            ? 'bg-[var(--text-muted)] cursor-not-allowed'
                            : 'btn-primary hover:hover:-translate-y-0.5'
                        }`}
                >
                    {loading ? (
                        <>
                            <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                            Starting...
                        </>
                    ) : (
                        <>
                            <Sparkles size={20} />
                            Generate Design Resume
                        </>
                    )}
                </button>
            </div>
        </div>
    );
};

export default UploadStep;
