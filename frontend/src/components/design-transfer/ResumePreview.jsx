import React, { useState, useEffect, useRef } from 'react';
import { ZoomIn, ZoomOut, RotateCcw, Maximize2 } from 'lucide-react';

/**
 * ResumePreview — Right panel with iframe-based live preview
 */
const ResumePreview = ({ previewUrl, refreshKey }) => {
    const [zoom, setZoom] = useState(70);
    const iframeRef = useRef(null);

    const zoomIn = () => setZoom(prev => Math.min(prev + 10, 150));
    const zoomOut = () => setZoom(prev => Math.max(prev - 10, 30));
    const resetZoom = () => setZoom(70);

    // Construct URL with cache-busting
    const iframeSrc = previewUrl ? `${previewUrl}?t=${refreshKey || Date.now()}` : '';

    return (
        <div className="h-full flex flex-col bg-[var(--bg-elevated)]/50">
            {/* Toolbar */}
            <div className="flex items-center justify-between px-4 py-2 bg-[var(--bg-secondary)] border-b border-[var(--border-subtle)]">
                <span className="text-xs font-medium text-secondary">Live Preview</span>
                <div className="flex items-center gap-1">
                    <button
                        onClick={zoomOut}
                        className="p-1.5 rounded hover:bg-[var(--bg-elevated)] text-[var(--text-muted)] transition-colors"
                        title="Zoom out"
                    >
                        <ZoomOut size={14} />
                    </button>
                    <span className="text-xs text-[var(--text-muted)] w-10 text-center font-mono">{zoom}%</span>
                    <button
                        onClick={zoomIn}
                        className="p-1.5 rounded hover:bg-[var(--bg-elevated)] text-[var(--text-muted)] transition-colors"
                        title="Zoom in"
                    >
                        <ZoomIn size={14} />
                    </button>
                    <button
                        onClick={resetZoom}
                        className="p-1.5 rounded hover:bg-[var(--bg-elevated)] text-[var(--text-muted)] transition-colors ml-1"
                        title="Reset zoom"
                    >
                        <RotateCcw size={14} />
                    </button>
                </div>
            </div>

            {/* Preview area */}
            <div className="flex-1 overflow-auto p-4 flex justify-center">
                <div
                    className="bg-white rounded-sm"
                    style={{
                        width: `${8.5 * 96 * (zoom / 100)}px`,
                        height: `${11 * 96 * (zoom / 100)}px`,
                        overflow: 'hidden',
                    }}
                >
                    {iframeSrc ? (
                        <iframe
                            ref={iframeRef}
                            src={iframeSrc}
                            title="Resume Preview"
                            className="border-0"
                            style={{
                                width: `${8.5 * 96}px`,
                                height: `${11 * 96}px`,
                                transform: `scale(${zoom / 100})`,
                                transformOrigin: 'top left',
                            }}
                        />
                    ) : (
                        <div className="w-full h-full flex items-center justify-center text-[var(--text-muted)] text-sm">
                            Preview will appear here
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

export default ResumePreview;
