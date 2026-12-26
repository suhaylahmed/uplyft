import { useAppStore } from '../store/useAppStore';
import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useInView } from '../hooks/useInView';
import TechCompaniesScroll from './TechCompaniesScroll';
import Logo from './Logo';

const resumePairs = [
    { bad: "Worked on the database", good: "Optimized SQL queries, reducing load times by 40%." },
    { bad: "Good communication skills", good: "Presented weekly data insights to C-level executives." },
    { bad: "Managed some people", good: "Directed a cross-functional team of 12 engineers." },
    { bad: "Made the app faster", good: "Implemented Redis caching to decrease latency by 300ms." },
    { bad: "Fixed lots of bugs", good: "Resolved 50+ critical production issues, improving uptime to 99.9%." }
];

function TypewriterText({ text, start, speed = 30 }) {
    const [displayed, setDisplayed] = useState('');
    useEffect(() => {
        if (!start) {
            setDisplayed('');
            return;
        }
        let i = 0;
        setDisplayed('');
        const interval = setInterval(() => {
            setDisplayed(text.slice(0, i + 1));
            i++;
            if (i >= text.length) clearInterval(interval);
        }, speed);
        return () => clearInterval(interval);
    }, [text, start, speed]);

    return (
        <span>
            {displayed}
            {start && displayed.length < text.length && <span className="inline-block w-1.5 h-4 ml-[1px] bg-[var(--text-muted)] animate-pulse align-middle" />}
        </span>
    );
}

function AnimatedResumeBackground({ className = '', style = {} }) {
    const [index, setIndex] = useState(0);
    const [phase, setPhase] = useState('type-bad');

    useEffect(() => {
        let timeout;
        if (phase === 'type-bad') timeout = setTimeout(() => setPhase('idle-bad'), 1500);
        else if (phase === 'idle-bad') timeout = setTimeout(() => setPhase('strike'), 600);
        else if (phase === 'strike') timeout = setTimeout(() => setPhase('type-good'), 600);
        else if (phase === 'type-good') timeout = setTimeout(() => setPhase('idle-good'), 2500);
        else if (phase === 'idle-good') timeout = setTimeout(() => setPhase('fade-out'), 3500);
        else if (phase === 'fade-out') timeout = setTimeout(() => {
            setIndex((prev) => (prev + 1) % resumePairs.length);
            setPhase('type-bad');
        }, 1200);
        return () => clearTimeout(timeout);
    }, [phase]);

    const currentPair = resumePairs[index];

    return (
        <div className={`pointer-events-none select-none transition-opacity duration-1000 ${phase === 'fade-out' ? 'opacity-0' : 'opacity-100'} ${className}`} style={style}>
            <div className="font-mono text-sm sm:text-base text-[var(--text-muted)] relative inline-flex items-center whitespace-nowrap">
                <span className="mr-3 text-red-400/80">-</span>
                <span className="relative inline-block">
                    <TypewriterText text={currentPair.bad} start={phase !== 'fade-out'} speed={40} />
                    <div
                        className="absolute top-1/2 left-[-2%] h-[1.5px] bg-red-400/80 transition-all duration-500 ease-out"
                        style={{ width: ['strike', 'type-good', 'idle-good', 'fade-out'].includes(phase) ? '104%' : '0%' }}
                    />
                </span>
            </div>

            <div className={`mt-2.5 sm:mt-3 font-mono text-sm sm:text-base relative flex items-start text-[var(--text-primary)] transition-opacity duration-500 ${['type-good', 'idle-good', 'fade-out'].includes(phase) ? 'opacity-100' : 'opacity-0'}`}>
                <span className="mr-3 font-bold text-green-500 mt-[1px]">+</span>
                <span className="font-medium drop-leading-relaxed max-w-full">
                    {['type-good', 'idle-good', 'fade-out'].includes(phase) && (
                        <TypewriterText text={currentPair.good} start={true} speed={25} />
                    )}
                </span>
            </div>
        </div>
    );
}

const missingSkillsVariations = [
    { target: "Product Manager", skill1: { name: "Agile/Scrum Leadership", level: "Critical", levelClass: "text-red-700 bg-red-50/80 border-red-100", badge: "text-red-500 bg-red-100/80", dot: "bg-red-400" }, skill2: { name: "Data Analysis (SQL)", level: "Medium", levelClass: "text-[var(--accent-primary)] bg-[rgba(74,147,219,0.06)] border-[rgba(74,147,219,0.2)]", badge: "text-[var(--accent-primary)] bg-[rgba(74,147,219,0.1)]", dot: "bg-[var(--accent-primary)]" } },
    { target: "Frontend Engineer", skill1: { name: "GraphQL Apollo", level: "Critical", levelClass: "text-red-700 bg-red-50/80 border-red-100", badge: "text-red-500 bg-red-100/80", dot: "bg-red-400" }, skill2: { name: "System Design", level: "High", levelClass: "text-[var(--accent-primary)] bg-[rgba(74,147,219,0.06)] border-[rgba(74,147,219,0.2)]", badge: "text-[var(--accent-primary)] bg-[rgba(74,147,219,0.1)]", dot: "bg-[var(--accent-primary)]" } },
    { target: "Data Scientist", skill1: { name: "AWS SageMaker", level: "Critical", levelClass: "text-red-700 bg-red-50/80 border-red-100", badge: "text-red-500 bg-red-100/80", dot: "bg-red-400" }, skill2: { name: "A/B Testing Exp.", level: "Medium", levelClass: "text-[var(--accent-primary)] bg-[rgba(74,147,219,0.06)] border-[rgba(74,147,219,0.2)]", badge: "text-[var(--accent-primary)] bg-[rgba(74,147,219,0.1)]", dot: "bg-[var(--accent-primary)]" } },
    { target: "UX/UI Designer", skill1: { name: "Framer Prototyping", level: "Critical", levelClass: "text-red-700 bg-red-50/80 border-red-100", badge: "text-red-500 bg-red-100/80", dot: "bg-red-400" }, skill2: { name: "Design Systems", level: "Medium", levelClass: "text-[var(--accent-primary)] bg-[rgba(74,147,219,0.06)] border-[rgba(74,147,219,0.2)]", badge: "text-[var(--accent-primary)] bg-[rgba(74,147,219,0.1)]", dot: "bg-[var(--accent-primary)]" } }
];

function AnimatedMissingSkillsBackground({ className = '', style = {} }) {
    const [phase, setPhase] = useState('init');
    const [foundCount, setFoundCount] = useState(0);
    const [variationIndex, setVariationIndex] = useState(0);

    const currentVariation = missingSkillsVariations[variationIndex];

    useEffect(() => {
        let timeout;
        if (phase === 'init') {
            setFoundCount(0);
            timeout = setTimeout(() => setPhase('scanning'), 1000);
        } else if (phase === 'scanning') {
            const interval = setInterval(() => {
                setFoundCount(prev => {
                    if (prev >= 2) {
                        clearInterval(interval);
                        setPhase('found');
                        return 2;
                    }
                    return prev + 1;
                });
            }, 800);
            return () => clearInterval(interval);
        } else if (phase === 'found') {
            timeout = setTimeout(() => setPhase('fade-out'), 3500);
        } else if (phase === 'fade-out') {
            timeout = setTimeout(() => {
                setVariationIndex((prev) => (prev + 1) % missingSkillsVariations.length);
                setPhase('init');
            }, 1200);
        }
        return () => clearTimeout(timeout);
    }, [phase]);

    return (
        <div className={`pointer-events-none select-none transition-opacity duration-1000 ${phase === 'fade-out' ? 'opacity-0' : 'opacity-100'} ${className}`} style={style}>
            <div className="font-mono text-sm sm:text-base text-[var(--text-primary)] mb-4 flex items-center justify-between px-1 border-b border-[var(--border-subtle)] pb-2">
                <span className="font-semibold flex items-center gap-2">
                    <svg className="w-5 h-5 text-[var(--accent-primary)]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                        <path strokeLinecap="round" strokeLinejoin="round" d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
                        <line x1="12" y1="9" x2="12" y2="13" />
                        <line x1="12" y1="17" x2="12.01" y2="17" />
                    </svg>
                    Missing Skills Breakdown
                </span>
                <span className="text-xs font-semibold text-[var(--text-muted)] uppercase tracking-wider">Target: {currentVariation.target}</span>
            </div>

            <div className="px-2 space-y-3">
                <div className="flex items-center justify-between text-xs font-semibold text-[var(--text-secondary)] mb-1">
                    <span>Identified Gaps</span>
                    {phase === 'scanning' && <span className="text-[var(--accent-primary)] flex items-center gap-1.5 animate-pulse"><div className="w-1.5 h-1.5 bg-[var(--accent-primary)] rounded-full" /> Scanning</span>}
                </div>

                <div className="space-y-2.5">
                    <div className={`flex items-center justify-between p-2.5 rounded-xl border transition-all duration-500 ${foundCount >= 1 ? currentVariation.skill1.levelClass : 'bg-[var(--bg-elevated)] border-transparent opacity-40'}`}>
                        <div className="flex items-center gap-2.5">
                            <div className={`w-1.5 h-1.5 rounded-full ${foundCount >= 1 ? currentVariation.skill1.dot : 'bg-[var(--text-muted)]'}`} />
                            <span className={`text-sm font-medium ${foundCount >= 1 ? 'text-[var(--text-primary)]' : 'text-[var(--text-secondary)]'}`}>{currentVariation.skill1.name}</span>
                        </div>
                        {foundCount >= 1 && <span className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider ${currentVariation.skill1.badge}`}>{currentVariation.skill1.level}</span>}
                    </div>

                    <div className={`flex items-center justify-between p-2.5 rounded-xl border transition-all duration-500 ${foundCount >= 2 ? currentVariation.skill2.levelClass : 'bg-[var(--bg-elevated)] border-transparent opacity-40'}`}>
                        <div className="flex items-center gap-2.5">
                            <div className={`w-1.5 h-1.5 rounded-full ${foundCount >= 2 ? currentVariation.skill2.dot : 'bg-[var(--text-muted)]'}`} />
                            <span className={`text-sm font-medium ${foundCount >= 2 ? 'text-[var(--text-primary)]' : 'text-[var(--text-secondary)]'}`}>{currentVariation.skill2.name}</span>
                        </div>
                        {foundCount >= 2 && <span className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider ${currentVariation.skill2.badge}`}>{currentVariation.skill2.level}</span>}
                    </div>
                </div>
            </div>
        </div>
    );
}

const Hero = () => {
    const navigate = useNavigate();
    const freeAccess = useAppStore((state) => state.freeAccess);
    const [scrolledFade, setScrolledFade] = useState(false);

    useEffect(() => {
        const handleScroll = () => {
            setScrolledFade(window.scrollY > 150);
        };
        window.addEventListener('scroll', handleScroll, { passive: true });
        return () => window.removeEventListener('scroll', handleScroll);
    }, []);

    const handleDemoClick = () => {
        const authToken = localStorage.getItem('authToken');
        if (authToken) {
            navigate('/tailor-resume');
        } else {
            navigate('/login?return_to=%2Ftailor-resume');
        }
    };

    const scrollToPricing = () => {
        document.getElementById('pricing-section')?.scrollIntoView({ behavior: 'smooth' });
    };

    return (
        <>
            <div className="relative min-h-screen flex flex-col justify-center items-center px-4 py-20 overflow-hidden bg-hero">
                {/* Soft clouds */}
                {/* Cloud 1: Large, left edge, peeking in — medium blur */}
                <div className="absolute pointer-events-none z-0" style={{
                    top: '35%', left: '-8%', width: '450px', height: '180px',
                    filter: 'blur(14px)', opacity: 0.60,
                    animation: 'cloud-drift 28s ease-in-out infinite'
                }}>
                    <svg viewBox="0 0 450 180" fill="white" xmlns="http://www.w3.org/2000/svg">
                        <path d="M60,160 C20,160 0,140 0,115 C0,90 15,75 35,70 C30,50 45,25 75,18 C95,13 115,20 130,35 C145,15 170,5 200,5 C230,5 250,18 260,40 C275,25 300,18 325,22 C355,28 375,50 375,75 C390,68 415,72 430,85 C445,98 450,115 440,130 C450,145 445,160 430,160 Z" />
                    </svg>
                </div>

                {/* Cloud 2: Wide, right side, upper — light blur */}
                <div className="absolute pointer-events-none z-0" style={{
                    top: '12%', right: '-5%', width: '380px', height: '150px',
                    filter: 'blur(12px)', opacity: 0.65,
                    animation: 'cloud-drift-reverse 25s ease-in-out infinite'
                }}>
                    <svg viewBox="0 0 380 150" fill="white" xmlns="http://www.w3.org/2000/svg">
                        <path d="M50,130 C15,130 0,110 0,90 C0,70 12,55 30,50 C25,35 40,15 65,10 C85,5 105,12 120,28 C135,10 155,0 185,0 C210,0 230,12 240,30 C255,18 275,12 295,15 C320,20 340,40 340,60 C355,55 370,62 378,78 C380,95 375,115 360,125 C370,130 365,130 350,130 Z" />
                    </svg>
                </div>

                {/* Cloud 3: Small, upper left — medium blur */}
                <div className="absolute pointer-events-none z-0" style={{
                    top: '8%', left: '15%', width: '220px', height: '90px',
                    filter: 'blur(16px)', opacity: 0.50,
                }}>
                    <svg viewBox="0 0 220 90" fill="white" xmlns="http://www.w3.org/2000/svg">
                        <path d="M30,75 C10,75 0,60 0,48 C0,35 10,25 22,22 C20,12 30,2 50,0 C65,-2 78,5 88,15 C98,5 112,0 130,0 C150,0 165,10 172,25 C182,18 195,15 208,20 C218,25 220,40 218,52 C220,65 215,75 200,75 Z" />
                    </svg>
                </div>

                {/* Cloud 4: Wide atmospheric, bottom — medium blur */}
                <div className="absolute pointer-events-none z-0" style={{
                    bottom: '5%', left: '20%', width: '500px', height: '140px',
                    filter: 'blur(16px)', opacity: 0.45,
                    animation: 'cloud-drift 30s ease-in-out infinite 3s'
                }}>
                    <svg viewBox="0 0 500 140" fill="white" xmlns="http://www.w3.org/2000/svg">
                        <path d="M70,120 C25,120 0,100 0,80 C0,58 18,42 42,38 C38,20 55,2 85,0 C110,-2 130,8 148,22 C165,5 190,-5 220,3 C245,10 260,28 265,48 C280,35 305,28 330,32 C360,38 380,58 380,78 C400,70 425,72 445,85 C465,98 475,112 470,120 Z" />
                    </svg>
                </div>

                {/* Cloud 5: Accent wisp, right middle — light blur */}
                <div className="absolute pointer-events-none z-0" style={{
                    top: '50%', right: '8%', width: '200px', height: '80px',
                    filter: 'blur(12px)', opacity: 0.55,
                    animation: 'cloud-drift-reverse 22s ease-in-out infinite 2s'
                }}>
                    <svg viewBox="0 0 200 80" fill="white" xmlns="http://www.w3.org/2000/svg">
                        <path d="M25,65 C8,65 0,52 0,40 C0,28 8,18 20,15 C18,8 25,0 42,0 C55,0 65,6 72,15 C80,5 95,0 112,2 C130,5 142,18 145,32 C155,28 168,30 178,40 C188,50 190,62 182,65 Z" />
                    </svg>
                </div>

                {/* Logo in top left for Landing Page */}
                <div className="absolute top-0 left-0 px-6 sm:px-8 lg:px-12 xl:px-16 h-20 flex items-center z-50">
                    <Logo />
                </div>

                {/* Animated Background Effects - Same as original */}
                <div className="fixed inset-0 z-0 overflow-hidden pointer-events-none">
                    {/* Animated Organic Shapes (Blobs) */}
                    <div className="blob blob-1" />
                    <div className="blob blob-2" />
                    <div className="blob blob-3" />

                    {/* Minimalistic Particles */}
                    <div className="particle particle-1" />
                    <div className="particle particle-2" />
                    <div className="particle particle-3" />
                    <div className="particle particle-4" />
                    <div className="particle particle-5" />
                </div>

                {/* Animations around the headline text */}
                <div className={`absolute inset-0 z-0 overflow-hidden pointer-events-none transition-opacity duration-700 ease-in-out ${scrolledFade ? 'opacity-0' : 'opacity-100'}`}>
                    {/* Extreme Bottom Left - Animated Missing Skills Background */}
                    <div className="absolute left-0 xl:left-[1%] bottom-[1%] xl:bottom-[2%] w-[240px] sm:w-[280px] md:w-[320px] hidden md:block opacity-40 md:opacity-60 -rotate-3">
                        <AnimatedMissingSkillsBackground />
                    </div>

                    {/* Bottom Right - Animated Resume Background */}
                    <div className="absolute right-[2%] xl:right-[4%] bottom-[8%] xl:bottom-[10%] w-[280px] sm:w-[320px] md:w-[380px] hidden md:block opacity-40 md:opacity-60 rotate-2">
                        <AnimatedResumeBackground />
                    </div>

                    {/* Floating shapes spread out safely away from central text */}
                    <div className="absolute left-[5%] top-[45%] animate-float-slow opacity-50">
                        <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round" className="text-[var(--accent-primary)]">
                            <circle cx="12" cy="12" r="10" />
                        </svg>
                    </div>
                    <div className="absolute right-[8%] top-[20%] animate-float-medium opacity-50">
                        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round" strokeLinejoin="round" className="text-[var(--accent-primary)]">
                            <rect x="3" y="3" width="18" height="18" rx="4" ry="4" transform="rotate(25 12 12)" />
                        </svg>
                    </div>
                    <div className="absolute left-[15%] bottom-[15%] animate-float-fast opacity-40">
                        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="text-[var(--accent-primary)]">
                            <path d="M12 2v20M2 12h20" />
                        </svg>
                    </div>
                    <div className="absolute right-[5%] bottom-[40%] animate-float-slow opacity-40" style={{ animationDelay: '-3s' }}>
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-[var(--accent-deep)]">
                            <polygon points="12 2 22 20 2 20" />
                        </svg>
                    </div>
                </div>

                <div className="relative z-10 text-center max-w-6xl animate-fade-up">
                    {/* Badge */}
                    <div className="mb-10 inline-flex items-center justify-center">
                        <a
                            href="https://llmonai.com"
                            target="_blank"
                            rel="noopener noreferrer"
                            aria-label="LLMONAI website"
                            className="badge-powered group inline-flex items-center gap-2 px-4 py-2 rounded-full hover:transition-all duration-300 whitespace-nowrap border border-[rgba(74,147,219,0.3)] hover:border-[var(--accent-primary)]"
                        >
                            <span className="text-xs font-semibold text-[var(--accent-primary)] uppercase tracking-widest">Powered By</span>
                            <div className="w-[1px] h-4 bg-[rgba(74,147,219,0.3)] flex-shrink-0"></div>
                            <img
                                src="/llmonai-webbb.png"
                                alt="LLMONAI"
                                className="h-8 w-auto object-contain transition-transform duration-300 group-hover:scale-110 flex-shrink-0"
                            />
                        </a>
                    </div>

                    {/* Headline - Semibold, Single Line, High Contrast */}
                    <h1 className="text-5xl md:text-7xl lg:text-[6rem] font-medium mb-7 text-[#0f2040] leading-[1.08] tracking-tight">
                        Make your experience stand out<br />
                        in an <span className="cooked-text">AI-first</span> job search.
                    </h1>

                    {/* Description - Solid font weight */}
                    <p className="text-lg md:text-xl font-normal text-secondary max-w-3xl mx-auto mt-8 mb-10 leading-relaxed">
                        Stop guessing and start winning <br></br>with AI-powered resume optimization and job matching.
                    </p>

                    {/* Social Proof Stats */}
                    <div className="flex items-center justify-center mb-10 mt-2">
                        <div className="flex items-center gap-1.5">
                            <div className="flex items-center gap-0.5">
                                {[...Array(5)].map((_, i) => (
                                    <span key={i} style={{ color: '#f59e0b', fontSize: '13px', lineHeight: 1 }}>★</span>
                                ))}
                            </div>
                            <span className="text-xs font-medium" style={{ color: '#4a93db' }}>300+ resumes optimised</span>
                        </div>
                    </div>

                    {/* CTA Buttons */}
                    <div className="flex flex-col sm:flex-row gap-4 justify-center">
                        <button
                            onClick={handleDemoClick}
                            className="btn-primary px-9 py-4 text-lg shadow-black-500/10"
                        >
                            Get Started
                        </button>
                        <button
                            onClick={freeAccess ? () => navigate('/demo') : scrollToPricing}
                            className="btn-secondary px-9 py-4 text-lg"
                        >
                            <span>{freeAccess ? 'Try a sample' : 'View Plans'}</span>
                        </button>
                    </div>
                </div>
            </div>

            <TechCompaniesScroll onDemoClick={handleDemoClick} />
        </>
    );
};

export default Hero;
