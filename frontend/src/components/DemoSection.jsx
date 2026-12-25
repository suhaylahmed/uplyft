import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { analyzeResumeJob, tailorWithKeywords } from '../api/analyze';
import { generateStarR } from '../api/interviewPrep';
import { useAppStore, useTailorResumeFile } from '../store/useAppStore';
import CoverLetterPreview from './CoverLetterPreview';
import GapSuggestions from './GapSuggestions';
import InterviewQuestions from './InterviewQuestions';
import ResumeEditReview from './ResumeEditReview';
import StarRStrategy from './StarRStrategy';

const FILE_TYPES = '.pdf,.docx';
const panel = 'rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] p-5 sm:p-7';
const input = 'w-full rounded-md border border-[var(--border-active)] bg-[var(--bg-secondary)] p-3 text-sm text-[var(--text-primary)]';
const action = 'inline-flex rounded-md bg-[#1c5496] px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50';

export default function DemoSection({ initialResumeFile, initialJobText, isLocked = false, lockMessage }) {
    const { file, setFile } = useTailorResumeFile();
    const [jobText, setJobText] = useState(initialJobText ?? useAppStore.getState().tailorResume.jobText);
    const [analysis, setAnalysis] = useState(null);
    const [proposal, setProposal] = useState(null);
    const [selected, setSelected] = useState({});
    const [examples, setExamples] = useState({});
    const [error, setError] = useState('');
    const [busy, setBusy] = useState('');
    const [saveOriginal, setSaveOriginal] = useState(false);
    const [stories, setStories] = useState(null);
    const [storiesBusy, setStoriesBusy] = useState(false);
    const [storiesError, setStoriesError] = useState('');
    const autoStarted = useRef(false);
    const reviewHeading = useRef(null);

    function clearResults() {
        setAnalysis(null);
        setProposal(null);
        setStories(null);
        setStoriesError('');
        setSelected({});
        setExamples({});
        setError('');
    }

    async function analyze(resume = file, posting = jobText) {
        if (isLocked) {
            setError(lockMessage);
            return;
        }
        clearResults();
        if (!resume || !posting.trim()) {
            setError('Choose a resume and paste a job description.');
            return;
        }
        setBusy('Reading resume and job requirements…');
        try {
            const { data } = await analyzeResumeJob(resume, '', posting, saveOriginal, resume.name);
            setAnalysis(data);
        } catch (err) {
            setError(err.message || 'The review could not finish. Try again.');
        } finally {
            setBusy('');
        }
    }

    useEffect(() => {
        if (!initialResumeFile || autoStarted.current) return;
        autoStarted.current = true;
        setFile(initialResumeFile);
        if (initialJobText?.trim() && !isLocked) analyze(initialResumeFile, initialJobText);
    }, [initialResumeFile, initialJobText, isLocked]);

    useEffect(() => {
        if (proposal) reviewHeading.current?.focus();
    }, [proposal]);

    async function review() {
        const selectedIds = Object.keys(selected).filter((id) => selected[id]);
        setProposal(null);
        setError('');
        setBusy('Preparing edits from your evidence…');
        try {
            const { data } = await tailorWithKeywords(file, jobText, selectedIds, examples);
            setProposal(data.result);
        } catch (err) {
            setError(err.message || 'The edits could not be prepared. Your original resume is still available.');
        } finally {
            setBusy('');
        }
    }

    async function prepareStories() {
        setStoriesBusy(true);
        setStoriesError('');
        try {
            const response = await generateStarR({
                questions: analysis.result.interview_questions.map((item) => (
                    typeof item === 'string' ? { question: item, category: 'General' } : item
                )),
                job_title: analysis.job_title || '',
                company: analysis.company || '',
                job_description_summary: jobText.slice(0, 500),
            });
            setStories(response.strategies);
        } catch {
            setStoriesError('Could not prepare interview strategies. Try again.');
        } finally {
            setStoriesBusy(false);
        }
    }

    const result = analysis?.result;
    const requirements = result?.requirements ?? [];
    const hasValidSelection = requirements.some((term) => (
        selected[term.id] && (term.evidence || (examples[term.id]?.trim().split(/\s+/).length ?? 0) >= 4)
    ));

    return (
        <div className="mx-auto max-w-4xl space-y-6 text-[var(--text-primary)]">
            <header>
                <h1 className="text-4xl font-semibold tracking-tight">Tailor to a job</h1>
                <p className="mt-2 text-[var(--text-secondary)]">See what the posting asks for, what your resume demonstrates, and what you can add with a real example.</p>
            </header>
            {isLocked ? <div className={panel}><p>{lockMessage}</p><Link to="/pricing" className="mt-3 inline-block text-[#2563b8] underline">View access options</Link></div> : (
                <form className={`${panel} space-y-4`} onSubmit={(event) => { event.preventDefault(); analyze(); }}>
                    <div>
                        <label htmlFor="tailor-resume-file" className="mb-1 block text-sm font-semibold">Resume (PDF or DOCX)</label>
                        <input disabled={!!busy} id="tailor-resume-file" className={input} type="file" accept={FILE_TYPES} onChange={(event) => { if (event.target.files[0]) { setFile(event.target.files[0]); clearResults(); } }} />
                        {file && <p className="mt-1 break-all text-sm text-[var(--text-secondary)]">{file.name}</p>}
                    </div>
                    <div>
                        <label htmlFor="tailor-job-description" className="mb-1 block text-sm font-semibold">Job description</label>
                        <textarea disabled={!!busy} id="tailor-job-description" className={input} rows={6} maxLength={30000} value={jobText} onChange={(event) => {
                            setJobText(event.target.value);
                            useAppStore.getState().setTailorResumeJobText(event.target.value);
                            clearResults();
                        }} />
                    </div>
                    <label className="flex items-center gap-2 text-sm"><input disabled={!!busy} type="checkbox" checked={saveOriginal} onChange={(event) => setSaveOriginal(event.target.checked)} /> Save the original resume to my account</label>
                    <button type="submit" className={action} disabled={!!busy || !file || !jobText.trim()}>Compare requirements</button>
                </form>
            )}
            {busy && <p role="status" className="text-sm text-[var(--text-secondary)]">{busy}</p>}
            {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
            {result && (
                <>
                    <section className={panel} aria-labelledby="job-requirements-heading">
                        <h2 id="job-requirements-heading" className="mb-4 text-2xl font-semibold">Requirements and evidence</h2>
                        {requirements.length === 0 && <p className="text-sm text-[var(--text-secondary)]">No supported skill terms were identified in this posting. Try pasting the full qualifications section.</p>}
                        {requirements.map((term) => (
                            <div key={term.id} className="space-y-2 border-t border-[var(--border-subtle)] py-4 text-sm">
                                <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                                    <h3 className="font-semibold">{term.keyword}</h3>
                                    <span className="capitalize text-[var(--text-secondary)]">{term.priority} · {term.evidence ? 'Evidence found' : 'Gap'}</span>
                                </div>
                                <p className="text-[var(--text-secondary)]"><strong>Job posting</strong> · {term.source}</p>
                                {term.evidence && <p className="text-[var(--text-secondary)]"><strong>Resume</strong> · {term.evidence}</p>}
                                <label className="inline-flex items-center gap-2">
                                    <input type="checkbox" disabled={!!busy} checked={!!selected[term.id]} onChange={(event) => setSelected({ ...selected, [term.id]: event.target.checked })} />
                                    {term.evidence ? 'Use the posting’s wording where it fits' : 'I have a real example for this skill'}
                                </label>
                                {!term.evidence && selected[term.id] && (
                                    <label className="block space-y-1">
                                        <span>Describe what you did with {term.keyword} and where you did it.</span>
                                        <textarea className={input} disabled={!!busy} rows={2} maxLength={340} value={examples[term.id] ?? ''} onChange={(event) => setExamples({ ...examples, [term.id]: event.target.value })} />
                                    </label>
                                )}
                            </div>
                        ))}
                        {requirements.length > 0 && <button type="button" onClick={review} disabled={!!busy || !hasValidSelection} className={action}>Prepare selected edits</button>}
                    </section>
                    <div ref={reviewHeading} tabIndex={-1}>
                        <ResumeEditReview
                            original={result.original_resume}
                            edits={proposal?.edits}
                            requirements={requirements}
                            notice={proposal?.keywords_skipped?.map((term) => `${term.keyword}: ${term.reason}`).join(' ')}
                        />
                    </div>
                    {result.gap_analysis && <details className={panel}><summary className="cursor-pointer font-semibold">Learning resources and projects</summary><GapSuggestions gapAnalysis={result.gap_analysis} /></details>}
                    {result.cover_letter && <details className={panel}><summary className="cursor-pointer font-semibold">Cover letter draft</summary><CoverLetterPreview coverLetter={result.cover_letter} jobTitle={analysis.job_title} company={analysis.company} savedResumeId={analysis.saved_resume_id} /></details>}
                    {result.interview_questions?.length > 0 && (
                        <details className={panel}>
                            <summary className="cursor-pointer font-semibold">Interview preparation</summary>
                            <div className="mt-4 space-y-4">
                                <InterviewQuestions questions={result.interview_questions} />
                                <button className={action} type="button" disabled={storiesBusy} onClick={prepareStories}>{storiesBusy ? 'Preparing…' : 'Prepare STAR+R examples'}</button>
                                {storiesError && <p role="alert">{storiesError}</p>}
                                {stories && <StarRStrategy strategies={stories} />}
                            </div>
                        </details>
                    )}
                </>
            )}
        </div>
    );
}
