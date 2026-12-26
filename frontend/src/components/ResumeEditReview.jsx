import { useEffect, useRef, useState } from 'react';
import { Check, ChevronLeft, ChevronRight, Download, RotateCcw, Sparkles, X } from 'lucide-react';
import { useTemplateDownload } from '../hooks/useTemplateDownload';
import { wordDiff } from '../lib/wordDiff';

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

/** Say why an edit was suggested, without the internal benchmark name. */
function reasonFor(edit) {
    if (edit.line_index == null) return 'Written from the example you gave.';
    const sources = [...new Set((edit.source || '').split('\n').filter(Boolean))];
    const benchmark = sources[0]?.match(/^Uplyft role benchmark · (.*) · /);
    if (benchmark) return `Uses the usual name for this skill in ${benchmark[1] || 'these'} roles.`;
    if (!sources.length || sources[0] === 'Original resume') return 'Reads more clearly. Your facts stay the same.';
    if (sources[0] === 'Job posting') return 'Reworded to fit the job posting.';
    return `The job posting says: “${sources.join(' … ')}”`;
}

function DiffText({ runs, as: Mark, className }) {
    return runs.map((run, index) => (
        run.changed ? <Mark key={index} className={`rounded px-0.5 ${className}`}>{run.text}</Mark> : <span key={index}>{run.text}</span>
    ));
}

const Removed = ({ runs }) => <DiffText runs={runs} as="del" className="bg-red-50 text-red-700" />;
const Added = ({ runs }) => <DiffText runs={runs} as="ins" className="bg-green-100 font-medium text-green-800 no-underline" />;

function EditCard({ edit, decision, onDecide }) {
    const isAddition = edit.line_index == null;
    const diff = wordDiff(edit.before, edit.after);
    return (
        <div className="rounded-xl border border-[var(--border-subtle)] p-4 sm:p-5">
            {/* Only the text is re-mounted per edit, so the buttons keep keyboard focus. */}
            <div key={edit.id} className="space-y-4 break-words leading-relaxed motion-safe:animate-[fadeSlideIn_0.25s_ease-out]">
                {!isAddition && (
                    <div>
                        <p className="text-sm font-semibold text-[var(--text-secondary)]">Now</p>
                        <p className="mt-1 max-w-[80ch] text-[var(--text-secondary)]"><Removed runs={diff.before} /></p>
                    </div>
                )}
                <div>
                    <p className="text-sm font-semibold text-[#2563b8]">{isAddition ? 'New line' : 'Suggested'}</p>
                    <p className="mt-1 max-w-[80ch] text-[var(--text-primary)]">{isAddition ? edit.after : <Added runs={diff.after} />}</p>
                </div>
                <p className="max-w-[80ch] text-sm text-[var(--text-secondary)]">{reasonFor(edit)}</p>
            </div>
            <div className="mt-5 flex flex-wrap gap-3">
                <button type="button" aria-pressed={decision === 'accepted'} onClick={() => onDecide('accepted')}
                    className="inline-flex min-h-11 flex-1 items-center justify-center gap-2 whitespace-nowrap rounded-lg border border-[#2563b8] bg-[#2563b8] px-4 text-sm font-semibold text-white hover:bg-[#1d4f94] sm:flex-none">
                    <Check size={16} aria-hidden="true" /> {isAddition ? 'Add this line' : 'Use this'}
                </button>
                <button type="button" aria-pressed={decision === 'skipped'} onClick={() => onDecide('skipped')}
                    className={`inline-flex min-h-11 flex-1 items-center justify-center gap-2 whitespace-nowrap rounded-lg border px-4 text-sm font-semibold text-[var(--text-primary)] hover:bg-[var(--bg-elevated)] sm:flex-none ${decision === 'skipped' ? 'border-[var(--border-active)] bg-[var(--bg-elevated)]' : 'border-[var(--border-subtle)]'}`}>
                    <X size={16} aria-hidden="true" /> {isAddition ? 'Leave it out' : 'Keep original'}
                </button>
                {decision && <p className="self-center text-sm text-[var(--text-secondary)]">{decision === 'accepted' ? 'You accepted this.' : isAddition ? 'You left this out.' : 'You kept the original.'}</p>}
            </div>
        </div>
    );
}

function DecisionRow({ edit, decision, byAi, onChange }) {
    const isAddition = edit.line_index == null;
    const accepted = decision === 'accepted';
    const status = accepted ? (byAi ? 'Accepted by AI' : 'Accepted') : (isAddition ? 'Left out' : 'Original kept');
    return (
        <li className="flex flex-wrap items-start gap-x-4 gap-y-2 py-4">
            <div className="min-w-0 flex-1 basis-60">
                <p className={`inline-flex items-center gap-1.5 text-sm font-semibold ${accepted ? 'text-green-700' : 'text-[var(--text-secondary)]'}`}>
                    {accepted ? <Check size={16} aria-hidden="true" /> : <X size={16} aria-hidden="true" />} {status}
                </p>
                <p className="mt-1 max-w-[80ch] break-words text-sm leading-relaxed text-[var(--text-primary)]">
                    {accepted && !isAddition ? <Added runs={wordDiff(edit.before, edit.after).after} /> : accepted || isAddition ? edit.after : edit.before}
                </p>
            </div>
            <button type="button" onClick={() => onChange(accepted ? 'skipped' : 'accepted')}
                className="min-h-11 whitespace-nowrap rounded-lg border border-[var(--border-subtle)] px-3 text-sm font-semibold text-[#2563b8] hover:bg-[var(--bg-elevated)]">
                {accepted ? 'Undo' : isAddition ? 'Add this line' : 'Use suggestion'}
            </button>
        </li>
    );
}

/**
 * Walk through proposed edits one at a time, or let AI answer whatever is left.
 * `onApply` receives the resume with accepted edits; `onUndecided` the number still unanswered.
 */
export default function ResumeEditReview({ original, edits = NO_EDITS, requirements, notice, actions, onApply, onUndecided, showDownload = true }) {
    const [decisions, setDecisions] = useState({}); // edit id -> { choice: 'accepted' | 'skipped', byAi }
    const [position, setPosition] = useState(0);
    const headingRef = useRef(null);
    const summaryRef = useRef(null);
    const startOver = () => {
        setDecisions({});
        setPosition(0);
    };
    useEffect(startOver, [edits, original]);

    const acceptedEdits = edits.filter((edit) => decisions[edit.id]?.choice === 'accepted');
    const undecided = edits.filter((edit) => !decisions[edit.id]);
    const isDone = edits.length > 0 && undecided.length === 0;
    const finalText = original ? applyEdits(original, acceptedEdits) : '';
    useEffect(() => { onApply?.(finalText); }, [finalText, onApply]);
    useEffect(() => { onUndecided?.(undecided.length); }, [undecided.length, onUndecided]);
    // The answered card is gone, so hand its keyboard focus to the summary.
    useEffect(() => { if (isDone) summaryRef.current?.focus({ preventScroll: true }); }, [isDone]);
    const { openPicker, isDownloading, picker, notices } = useTemplateDownload(finalText);
    if (!original) return null;

    const current = edits[position] ?? edits[0];

    function decide(choice) {
        const next = { ...decisions, [current.id]: { choice } };
        setDecisions(next);
        const isOpen = (edit) => !next[edit.id];
        const later = edits.findIndex((edit, index) => index > position && isOpen(edit));
        const target = later === -1 ? edits.findIndex(isOpen) : later;
        if (target !== -1) setPosition(target);
    }

    function letAiDecide() {
        setDecisions({ ...decisions, ...Object.fromEntries(undecided.map((edit) => [edit.id, { choice: 'accepted', byAi: true }])) });
    }

    const arrow = 'inline-flex h-11 w-11 items-center justify-center rounded-lg border border-[var(--border-subtle)] text-[var(--text-primary)] hover:bg-[var(--bg-elevated)] disabled:opacity-40';

    return (
        <section aria-labelledby="edit-review-heading" className="min-w-0 space-y-4 rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] p-4 sm:p-6">
            <h2 id="edit-review-heading" ref={headingRef} tabIndex={-1} className="text-2xl font-semibold text-[var(--text-primary)] focus:outline-none">Review edits</h2>
            {notice && <p role="status" className="text-sm text-[var(--text-secondary)]">{notice}</p>}
            {requirements?.length > 0 && <Coverage requirements={requirements} accepted={acceptedEdits} />}
            {edits.length === 0 && <p className="text-sm text-[var(--text-secondary)]">There are no proposed edits to apply. You can still download the original text as a PDF.</p>}
            {edits.length > 0 && (
                <p aria-live="polite" className="text-sm text-[var(--text-secondary)]">
                    {acceptedEdits.length} of {edits.length} accepted. Only accepted edits go into your resume.
                </p>
            )}

            {edits.length > 0 && !isDone && (
                <>
                    <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 rounded-xl bg-[var(--bg-elevated)] p-4">
                        <p className="min-w-0 flex-1 basis-60 text-sm text-[var(--text-primary)]">
                            Want to skip this? AI will accept every suggestion you haven't answered. You can undo any of them.
                        </p>
                        <button type="button" onClick={letAiDecide}
                            className="inline-flex min-h-11 items-center gap-2 whitespace-nowrap rounded-lg border border-[var(--border-active)] bg-[var(--bg-secondary)] px-4 text-sm font-semibold text-[#2563b8] hover:bg-[var(--bg-primary)]">
                            <Sparkles size={16} aria-hidden="true" /> {undecided.length < edits.length ? 'Let AI decide the rest' : 'Let AI decide'}
                        </button>
                    </div>

                    <div className="flex items-center gap-4">
                        <p className="whitespace-nowrap text-sm font-semibold text-[var(--text-primary)]">Edit {position + 1} of {edits.length}</p>
                        <div aria-hidden="true" className="h-1.5 flex-1 overflow-hidden rounded-full bg-[var(--bg-elevated)]">
                            <div className="h-full origin-left rounded-full bg-[#2563b8] motion-safe:transition-transform motion-safe:duration-300"
                                style={{ transform: `scaleX(${(edits.length - undecided.length) / edits.length})` }} />
                        </div>
                        {edits.length > 1 && (
                            <div className="flex gap-2">
                                <button type="button" aria-label="Previous edit" className={arrow} disabled={position === 0} onClick={() => setPosition(position - 1)}>
                                    <ChevronLeft size={18} aria-hidden="true" />
                                </button>
                                <button type="button" aria-label="Next edit" className={arrow} disabled={position >= edits.length - 1} onClick={() => setPosition(position + 1)}>
                                    <ChevronRight size={18} aria-hidden="true" />
                                </button>
                            </div>
                        )}
                    </div>

                    <EditCard edit={current} decision={decisions[current.id]?.choice} onDecide={decide} />
                </>
            )}

            {isDone && (
                <div className="motion-safe:animate-[fadeSlideIn_0.25s_ease-out]">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                        <h3 ref={summaryRef} tabIndex={-1} className="text-lg font-semibold text-[var(--text-primary)] focus:outline-none">Your choices</h3>
                        <button type="button" onClick={() => { startOver(); headingRef.current?.focus({ preventScroll: true }); }} className="inline-flex min-h-11 items-center gap-2 text-sm font-semibold text-[#2563b8] hover:underline">
                            <RotateCcw size={16} aria-hidden="true" /> Start over
                        </button>
                    </div>
                    <ul className="divide-y divide-[var(--border-subtle)]">
                        {edits.map((edit) => (
                            <DecisionRow key={edit.id} edit={edit} decision={decisions[edit.id].choice} byAi={decisions[edit.id].byAi}
                                onChange={(choice) => setDecisions({ ...decisions, [edit.id]: { choice } })} />
                        ))}
                    </ul>
                </div>
            )}

            <details className="border-t border-[var(--border-subtle)] pt-4">
                <summary className="cursor-pointer text-sm font-semibold text-[var(--text-primary)]">Preview the export</summary>
                <pre className="mt-3 whitespace-pre-wrap break-words text-sm leading-relaxed text-[var(--text-secondary)]">{finalText}</pre>
            </details>
            {(showDownload || actions) && (
                <div className="flex flex-wrap items-center gap-3">
                    {showDownload && <button type="button" disabled={isDownloading} onClick={openPicker} className="inline-flex items-center gap-2 rounded-md bg-[#1c5496] px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">
                        <Download size={16} aria-hidden="true" /> {isDownloading ? 'Preparing PDF…' : 'Download PDF'}
                    </button>}
                    {actions?.(finalText)}
                </div>
            )}
            {notices}
            {picker}
        </section>
    );
}
