import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Download } from 'lucide-react';
import Logo from '../components/Logo';
import { SampleEvidence, sampleResume } from '../components/Hero';
import { saveResumePdf } from '../api/analyze';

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
        <main className="min-h-screen bg-[#eef5fa] px-6 pb-16 text-[#17304b]">
            <div className="mx-auto max-w-5xl">
                <header className="flex items-center justify-between border-b border-[#cddce9] py-5">
                    <Logo />
                    <Link to="/tailor-resume" className="text-sm font-semibold text-[#1a5191] hover:underline">Use my resume</Link>
                </header>
                <h1 className="mb-3 mt-10 text-4xl font-semibold tracking-tight">Read a sample resume review</h1>
                <p className="mb-8 max-w-xl text-[#435c72]">Maya is applying for an internship. Compare the job requirement with her original work, then see how the accepted edit reads in the PDF.</p>
                <div className="grid gap-8 md:grid-cols-2">
                    <SampleEvidence />
                    <section className="border border-[#cad8e5] bg-white p-6 sm:p-8">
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
