import { ArrowDownRight, ArrowRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import Logo from './Logo';

export const sampleResume = [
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

export function SampleEvidence() {
    return (
        <div className="border border-[#cad8e5] bg-white p-6 shadow-[8px_8px_0_#dce9f4] sm:p-8">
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

export default function Hero() {
    return (
        <section className="bg-[#eef5fa] text-[#17304b]">
            <div className="mx-auto max-w-6xl px-6 sm:px-10">
                <header className="flex items-center justify-between border-b border-[#cddce9] py-5">
                    <Logo />
                    <Link to="/login" className="text-sm font-semibold text-[#1a5191] hover:underline">Sign in</Link>
                </header>
                <div className="grid items-center gap-12 py-12 md:grid-cols-[1.05fr_1fr] md:py-20">
                    <div>
                        <h1 className="max-w-xl text-5xl font-semibold leading-[1.04] tracking-[-0.06em] sm:text-6xl lg:text-7xl">
                            Show what you’ve done.
                        </h1>
                        <p className="mt-6 max-w-md text-lg leading-7 text-[#435c72]">
                            Compare your resume with a job posting, see the evidence behind each suggested edit, and decide what makes it into the final PDF.
                        </p>
                        <div className="mt-7 flex flex-wrap items-center gap-x-6 gap-y-4">
                            <Link to="/demo" className="inline-flex items-center gap-2 bg-[#1c5496] px-5 py-3 font-semibold text-white hover:bg-[#163f70]">
                                Try a sample <ArrowDownRight size={17} aria-hidden="true" />
                            </Link>
                            <Link to="/tailor-resume" className="inline-flex items-center gap-2 py-3 font-semibold text-[#1a5191] hover:underline">
                                Use my resume <ArrowRight size={17} aria-hidden="true" />
                            </Link>
                        </div>
                    </div>
                    <SampleEvidence />
                </div>
            </div>
        </section>
    );
}
