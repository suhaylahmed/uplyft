import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import client from '../api/client';
import { downloadResumePDF } from '../api/analyze';
import { useAppStore, useEnhanceResumeFile } from '../store/useAppStore';
import ResumeEditReview from './ResumeEditReview';

const action = 'rounded-md bg-[#1c5496] px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50';

export default function EnhanceResume({ initialResumeFile }) {
    const navigate = useNavigate();
    const { file, setFile } = useEnhanceResumeFile();
    const ratingContext = useAppStore((state) => state.enhanceResume.ratingContext);
    const setRatingContext = useAppStore((state) => state.setEnhanceResumeRatingContext);
    const [result, setResult] = useState(null);
    const [busy, setBusy] = useState(false);
    const [transferring, setTransferring] = useState(false);
    const [saveOriginal, setSaveOriginal] = useState(false);
    const [error, setError] = useState('');

    useEffect(() => {
        if (initialResumeFile) {
            setFile(initialResumeFile);
            setRatingContext(null);
            setResult(null);
        }
    }, [initialResumeFile, setFile, setRatingContext]);

    async function analyze(event) {
        event.preventDefault();
        if (!file) return;
        setBusy(true);
        setError('');
        setResult(null);
        const data = new FormData();
        data.set('resume_file', file);
        data.set('save_resume', String(saveOriginal));
        if (ratingContext?.fingerprint) {
            data.set('resume_fingerprint', ratingContext.fingerprint);
            data.set('inferred_role', ratingContext.role ?? '');
            data.set('target_industry', ratingContext.industry ?? '');
        }
        try {
            const response = await client.post('/enhance', data);
            setResult(response.data.result);
        } catch (err) {
            setError(err.message || 'Could not review this resume. Try again.');
        } finally {
            setBusy(false);
        }
    }

    async function usePdf(path, resumeText) {
        setTransferring(true);
        setError('');
        try {
            const blob = await downloadResumePDF(resumeText);
            navigate(path, { state: { resumeFile: new File([blob], 'uplyft-resume.pdf', { type: 'application/pdf' }) } });
        } catch {
            setError('The resume could not be transferred. Your edits are still available.');
        } finally {
            setTransferring(false);
        }
    }

    return (
        <div className="mx-auto max-w-4xl space-y-6 px-4 py-8 text-[var(--text-primary)] sm:px-8">
            <header>
                <h1 className="text-4xl font-semibold tracking-tight">Enhance resume</h1>
                <p className="mt-2 text-[var(--text-secondary)]">Review clearer wording and relevant terms drawn from the work already described in your resume.</p>
            </header>
            <form className="space-y-4 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] p-5 sm:p-7" onSubmit={analyze}>
                <div>
                    <label className="mb-1 block text-sm font-semibold" htmlFor="enhance-resume-file">Resume (PDF or DOCX)</label>
                    <input type="file" id="enhance-resume-file" accept=".pdf,.docx" disabled={busy} className="w-full rounded-md border border-[var(--border-active)] p-3 text-sm" onChange={(event) => {
                        if (event.target.files[0]) {
                            setFile(event.target.files[0]);
                            setRatingContext(null);
                            setResult(null);
                            setError('');
                        }
                    }} />
                    {file && <p className="mt-1 break-all text-sm text-[var(--text-secondary)]">{file.name}</p>}
                </div>
                <label className="flex items-center gap-2 text-sm"><input disabled={busy} type="checkbox" checked={saveOriginal} onChange={(event) => setSaveOriginal(event.target.checked)} /> Save the original resume to my account</label>
                <button type="submit" className={action} disabled={!file || busy}>{busy ? 'Reviewing resume…' : 'Review resume'}</button>
            </form>
            {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
            {result && (
                <ResumeEditReview
                    original={result.original_resume}
                    edits={result.edits}
                    notice={result.review_notice}
                    actions={(text) => (
                        <>
                            <button className="text-sm font-semibold text-[#2563b8] underline" type="button" onClick={() => navigate('/resume-builder', { state: { enhancedResume: text } })}>Open in Resume Builder</button>
                            <button className="text-sm font-semibold text-[#2563b8] underline disabled:opacity-50" type="button" disabled={transferring} onClick={() => usePdf('/tailor-resume', text)}>Tailor to a job</button>
                            <button className="text-sm font-semibold text-[#2563b8] underline disabled:opacity-50" type="button" disabled={transferring} onClick={() => usePdf('/jobs-for-you', text)}>Find jobs</button>
                        </>
                    )}
                />
            )}
        </div>
    );
}
