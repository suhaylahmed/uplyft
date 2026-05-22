import React from 'react';
import { FileText } from 'lucide-react';

/**
 * Sample Resumes component
 */
const SampleResumes = ({ samples }) => {
    if (!samples || samples.length === 0) {
        return null;
    }

    return (
        <div>
            <h3 className="text-xl font-semibold mb-4 text-primary">Sample Resumes</h3>
            <p className="text-sm text-muted mb-6">
                Reference these successful resumes for your target role
            </p>
            <div className="grid md:grid-cols-2 gap-4">
                {samples.map((sample, i) => (
                    <a
                        key={i}
                        href={sample.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-4 p-4 bg-[var(--bg-elevated)] rounded-xl border border-[var(--border-active)] hover:border-[var(--border-active)] hover:bg-[var(--bg-elevated)] transition-all group"
                    >
                        <div className="flex-shrink-0 w-10 h-10 rounded-lg bg-[var(--bg-elevated)] flex items-center justify-center group-hover:scale-110 transition-transform">
                            <FileText className="w-5 h-5 text-[#4a93db]" />
                        </div>
                        <div className="flex-1 min-w-0">
                            <p className="font-medium text-primary truncate">{sample.title || `Sample ${i + 1}`}</p>
                            <p className="text-sm text-muted truncate">{sample.description || 'View resume'}</p>
                        </div>
                        <span className="text-muted group-hover:text-[#4a93db] transition-colors">→</span>
                    </a>
                ))}
            </div>
        </div>
    );
};

export default SampleResumes;
