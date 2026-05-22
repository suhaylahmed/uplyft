import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const MarkdownRenderer = ({ content, className = '' }) => {
    if (!content) return null;

    return (
        <div className={`prose prose-sm max-w-none ${className}`}>
            <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                    // Custom styling for headers
                    h1: ({ node, ...props }) => (
                        <h1 className="text-xl font-bold text-primary mb-4 mt-6 border-b-2 border-[var(--border-active)] pb-2" {...props} />
                    ),
                    h2: ({ node, ...props }) => (
                        <h2 className="text-lg font-semibold text-primary mb-3 mt-5 text-[#4a93db]" {...props} />
                    ),
                    h3: ({ node, ...props }) => (
                        <h3 className="text-base font-semibold text-secondary mb-2 mt-4 text-[#4a93db]" {...props} />
                    ),
                    h4: ({ node, ...props }) => (
                        <h4 className="text-sm font-semibold text-secondary mb-2 mt-3" {...props} />
                    ),
                    // Custom styling for paragraphs
                    p: ({ node, ...props }) => (
                        <p className="text-sm text-secondary mb-3 leading-relaxed" {...props} />
                    ),
                    // Custom styling for lists
                    ul: ({ node, ...props }) => (
                        <ul className="list-disc list-inside mb-3 space-y-1 text-sm text-secondary" {...props} />
                    ),
                    ol: ({ node, ...props }) => (
                        <ol className="list-decimal list-inside mb-3 space-y-1 text-sm text-secondary" {...props} />
                    ),
                    li: ({ node, ...props }) => (
                        <li className="text-sm text-secondary ml-4" {...props} />
                    ),
                    // Custom styling for strong/bold text
                    strong: ({ node, ...props }) => (
                        <strong className="font-semibold text-primary" {...props} />
                    ),
                    // Custom styling for emphasis/italic
                    em: ({ node, ...props }) => (
                        <em className="italic text-secondary" {...props} />
                    ),
                    // Custom styling for blockquotes
                    blockquote: ({ node, ...props }) => (
                        <blockquote className="border-l-4 border-[var(--border-active)] pl-4 italic text-muted my-3 bg-[var(--bg-elevated)] py-2 rounded-r" {...props} />
                    ),
                    // Custom styling for code
                    code: ({ node, inline, ...props }) => (
                        inline ? (
                            <code className="bg-[var(--bg-elevated)] px-1 py-0.5 rounded text-xs font-mono text-[#4a93db]" {...props} />
                        ) : (
                            <code className="block bg-[var(--bg-elevated)] p-3 rounded text-xs font-mono overflow-x-auto my-3" {...props} />
                        )
                    ),
                    // Custom styling for links
                    a: ({ node, ...props }) => (
                        <a className="text-[#4a93db] hover:text-[#6B2FD4] underline" target="_blank" rel="noopener noreferrer" {...props} />
                    ),
                    // Custom styling for horizontal rules
                    hr: ({ node, ...props }) => (
                        <hr className="my-4 border-t border-[var(--border-subtle)]" {...props} />
                    ),
                    // Custom styling for tables
                    table: ({ node, ...props }) => (
                        <table className="w-full border-collapse mb-4 text-sm" {...props} />
                    ),
                    thead: ({ node, ...props }) => (
                        <thead className="bg-[var(--bg-elevated)]" {...props} />
                    ),
                    th: ({ node, ...props }) => (
                        <th className="border border-[var(--border-subtle)] px-3 py-2 text-left font-semibold text-primary" {...props} />
                    ),
                    td: ({ node, ...props }) => (
                        <td className="border border-[var(--border-subtle)] px-3 py-2 text-secondary" {...props} />
                    ),
                }}
            >
                {content}
            </ReactMarkdown>
        </div>
    );
};

export default MarkdownRenderer;
