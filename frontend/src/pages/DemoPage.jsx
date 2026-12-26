import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Download } from 'lucide-react';
import Logo from '../components/Logo';
import { saveResumePdf } from '../api/analyze';

const sampleResume = [
    'Maya Chen',
    'Software Engineering Student',
    '',
    'EDUCATION',
    'BSc Computer Science — Expected 2027',
    '',
    'PROJECTS',
    'Campus Club Dashboard',
    '• Built a dashboard for campus club events and wrote PostgreSQL queries for attendance reports.',
    '',
    'SKILLS',
    'Python, PostgreSQL, Git',
].join('\n');

function SampleEvidence() {
    return (
        <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] p-6 sm:p-8">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#dce6ee] pb-4">
                <p className="font-semibold text-[#17304b]">Data Engineering Intern</p>
                <span className="font-mono text-xs text-[#4e667c]">Fictional example</span>
            </div>
            <div className="space-y-5 pt-5">
                <div>
                    <p className="mb-1 text-sm font-semibold text-[#17304b]">Job requirement</p>
                    <p className="text-sm leading-6 text-[#435c72]">“Use SQL and PostgreSQL to build reports from structured data.”</p>
                </div>
                <div>
                    <p className="mb-1 text-sm font-semibold text-[#17304b]">Evidence in the resume</p>
                    <p className="text-sm leading-6 text-[#435c72]">“Wrote Postgres queries for campus club attendance reports.”</p>
                </div>
                <div className="border-l-2 border-[#2563b8] bg-[#eff5fb] p-4">
                    <p className="mb-1 text-sm font-semibold text-[#194982]">Suggested edit</p>
                    <p className="text-sm leading-6 text-[#17304b]">Wrote <strong>PostgreSQL queries</strong> for campus club attendance reports.</p>
                </div>
                <p className="border-t border-[#dce6ee] pt-4 text-sm text-[#435c72]"><strong className="text-[#17304b]">Still a gap</strong> · Kubernetes</p>
            </div>
        </div>
    );
}

export default function DemoPage() {
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');

    async function downloadSample() {
        setBusy(true);
        setError('');
        try {
            await saveResumePdf(sampleResume, 'uplyft-sample.pdf');
        } catch {
            setError('Could not download the sample. Try again.');
        } finally {
            setBusy(false);
        }
    }

    return (
        <main className="min-h-screen bg-surface relative overflow-hidden px-6 pb-16 text-primary">
            <div aria-hidden="true" className="orb-warm w-[400px] h-[400px] top-[-5%] right-[-5%] opacity-20 fixed" />
            <div aria-hidden="true" className="orb-blue w-[400px] h-[400px] bottom-[20%] left-[-5%] opacity-15 fixed" />
            <div className="relative mx-auto max-w-5xl">
                <header className="flex items-center justify-between border-b border-[#cddce9] py-5">
                    <Logo />
                    <Link to="/tailor-resume" className="text-sm font-semibold text-[#1a5191] hover:underline">Use my resume</Link>
                </header>
                <h1 className="mb-3 mt-10 text-4xl font-semibold tracking-tight">Read a sample resume review</h1>
                <p className="mb-8 max-w-xl text-[#435c72]">Maya is applying for an internship. Compare the job requirement with her original work, then see how the accepted edit reads in the PDF.</p>
                <div className="grid gap-8 md:grid-cols-2">
                    <SampleEvidence />
                    <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-secondary)] p-6 sm:p-8">
                        <h2 className="mb-4 text-lg font-semibold">Resume excerpt</h2>
                        <p className="mb-1 text-sm font-semibold">Campus Club Dashboard</p>
                        <p className="text-sm leading-6 text-[#435c72]">Built a dashboard for campus club events and wrote PostgreSQL queries for attendance reports.</p>
                        <button type="button" onClick={downloadSample} disabled={busy} className="mt-6 inline-flex items-center gap-2 bg-[#1c5496] px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">
                            <Download size={16} aria-hidden="true" /> {busy ? 'Preparing PDF…' : 'Download sample PDF'}
                        </button>
                        {error && <p role="alert" className="mt-3 text-sm text-red-700">{error}</p>}
                    </section>
                </div>
            </div>
        </main>
    );
}
