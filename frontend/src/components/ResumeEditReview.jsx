import { useEffect, useState } from 'react';
import { Download } from 'lucide-react';
import { saveResumePdf } from '../api/analyze';

const NO_EDITS = [];

function applyEdits(original, edits) {
    const lines = original.split('\n');
    const additional = [];
    edits.forEach((edit) => {
        if (edit.line_index == null) {
            additional.push(edit.after);
        } else if (lines[edit.line_index] === edit.before) {
            lines[edit.line_index] = edit.after;
        }
    });
    if (additional.length) lines.push('', 'ADDITIONAL EXPERIENCE', ...additional);
    return lines.join('\n');
}

function Coverage({ requirements, accepted }) {
    const added = new Set(accepted.flatMap((edit) => edit.keyword_ids ?? []));
    return (
        <div aria-live="polite" className="flex flex-wrap gap-x-6 gap-y-2 text-sm text-[var(--text-secondary)]">
            {['required', 'preferred', 'mentioned'].map((priority) => {
                const group = requirements.filter((item) => item.priority === priority);
                if (!group.length) return null;
                const before = group.filter((item) => item.evidence).length;
                const after = group.filter((item) => item.evidence || added.has(item.id)).length;
                const label = priority === 'mentioned' ? 'Other posting terms' : priority[0].toUpperCase() + priority.slice(1);
                return <p key={priority}><strong>{label}</strong> · {before}/{group.length} before · {after}/{group.length} with accepted edits</p>;
            })}
        </div>
    );
}

export default function ResumeEditReview({ original, edits = NO_EDITS, requirements, notice, actions, onApply, showDownload = true }) {
    const [allowed, setAllowed] = useState(new Set());
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    useEffect(() => {
        setAllowed(new Set());
        setError('');
    }, [edits, original]);

    const acceptedEdits = edits.filter((edit) => allowed.has(edit.id));
    const finalText = original ? applyEdits(original, acceptedEdits) : '';
    useEffect(() => { onApply?.(finalText); }, [finalText, onApply]);
    if (!original) return null;

    function toggle(id) {
        setAllowed((current) => {
            const next = new Set(current);
            if (next.has(id)) next.delete(id);
            else next.add(id);
            return next;
        });
    }

    async function download() {
        setError('');
        setBusy(true);
        try {
            await saveResumePdf(finalText);
        } catch {
            setError('Could not make the PDF. Your selections are still here.');
        } finally {
            setBusy(false);
        }
    }

    return (
        <section aria-labelledby="edit-review-heading" className="space-y-4 rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] p-6">
            <h2 id="edit-review-heading" className="text-2xl font-semibold text-[var(--text-primary)]">Review edits</h2>
            {notice && <p role="status" className="text-sm text-[var(--text-secondary)]">{notice}</p>}
            {requirements?.length > 0 && <Coverage requirements={requirements} accepted={acceptedEdits} />}
            {edits.length === 0 && <p className="text-sm text-[var(--text-secondary)]">There are no proposed edits to apply. You can still download the original text as a PDF.</p>}
            {edits.length > 0 && (
                <div className="flex flex-wrap items-center justify-between gap-3">
                    <p aria-live="polite" className="text-sm text-[var(--text-secondary)]">
                        {acceptedEdits.length} of {edits.length} accepted. Only accepted edits go into your resume.
                    </p>
                    <button type="button" className="text-sm font-semibold text-[#2563b8] hover:underline"
                        onClick={() => setAllowed(new Set(acceptedEdits.length === edits.length ? [] : edits.map((edit) => edit.id)))}>
                        {acceptedEdits.length === edits.length ? 'Clear all' : 'Accept all'}
                    </button>
                </div>
            )}
            {edits.map((edit) => (
                <article key={edit.id} className="space-y-3 border-t border-[var(--border-subtle)] pt-4 text-sm">
                    <div className="grid gap-3 sm:grid-cols-2">
                        <div>
                            <p className="font-semibold text-[var(--text-primary)]">{edit.before ? 'Original' : 'Your confirmed example'}</p>
                            <p className="text-[var(--text-secondary)]">{edit.before || edit.evidence}</p>
                        </div>
                        <div className="border-l-2 border-[#2563b8] pl-3">
                            <p className="font-semibold text-[var(--text-primary)]">Proposed {edit.line_index == null ? 'addition' : 'edit'}</p>
                            <p className="text-[var(--text-secondary)]">{edit.after}</p>
                        </div>
                    </div>
                    <p className="whitespace-pre-line text-[var(--text-secondary)]"><strong>Source</strong> · {edit.source}</p>
                    <label className="inline-flex items-center gap-2 font-medium text-[var(--text-primary)]">
                        <input type="checkbox" checked={allowed.has(edit.id)} onChange={() => toggle(edit.id)} />
                        Accept this edit
                    </label>
                </article>
            ))}
            <details className="border-t border-[var(--border-subtle)] pt-4">
                <summary className="cursor-pointer text-sm font-semibold text-[var(--text-primary)]">Preview the export</summary>
                <pre className="mt-3 whitespace-pre-wrap break-words text-sm leading-relaxed text-[var(--text-secondary)]">{finalText}</pre>
            </details>
            <div className="flex flex-wrap items-center gap-3">
                {showDownload && <button type="button" disabled={busy} onClick={download} className="inline-flex items-center gap-2 rounded-md bg-[#1c5496] px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">
                    <Download size={16} aria-hidden="true" /> {busy ? 'Preparing PDF…' : 'Download PDF'}
                </button>}
                {actions?.(finalText)}
            </div>
            {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        </section>
    );
}
