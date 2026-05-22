import React from 'react';
import { Target, Search, Sparkles, Lightbulb, Building, Mic } from 'lucide-react';

const Differentiators = () => {
    const features = [
        {
            title: 'Real gap analysis',
            desc: 'Not generic scoring. See exactly what skills, certs, and projects you need.',
            icon: Target,
            color: 'var(--accent-primary)',
        },
        {
            title: 'ATS keyword embedding',
            desc: 'Automatically optimize your resume for applicant tracking systems.',
            icon: Search,
            color: 'var(--accent-deep)',
        },
        {
            title: 'Resume + cover letter tailoring',
            desc: 'Generate customized versions for each job in seconds.',
            icon: Sparkles,
            color: 'var(--accent-purple)',
        },
        {
            title: 'Portfolio project recommendations',
            desc: 'Build projects that directly address your skill gaps.',
            icon: Lightbulb,
            color: 'var(--accent-amber)',
        },
        {
            title: 'What big tech companies ask',
            desc: 'Get likely questions with context from actual job postings at top companies.',
            icon: Building,
            color: 'var(--accent-green)',
        },
        {
            title: 'Interview prep',
            desc: 'Get likely questions with context from the actual job posting.',
            icon: Mic,
            color: 'var(--accent-pink)',
        }
    ];

    return (
        <div className="py-24 px-4 relative overflow-hidden">
            <div className="orb-blue w-[300px] h-[300px] top-[10%] left-[-5%] opacity-30" />
            <div className="orb-warm w-[250px] h-[250px] bottom-[10%] right-[-5%] opacity-25" />

            <div className="max-w-6xl mx-auto relative z-10">
                <h2 className="text-4xl font-medium text-center mb-4 text-primary">
                    Why we're <span className="text-gradient font-semibold">different</span>
                </h2>
                <p className="text-center text-secondary mb-14 max-w-2xl mx-auto">
                    More than just resume scoring. We give you actionable insights to land your dream job.
                </p>

                <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {features.map((f, i) => (
                        <div
                            key={i}
                            className="card group cursor-default card-hover"
                            style={{ animationDelay: `${i * 100}ms` }}
                        >
                            <div
                                className="w-12 h-12 rounded-xl flex items-center justify-center mb-4 group-hover:scale-110 transition-transform duration-300"
                                style={{ backgroundColor: `color-mix(in srgb, ${f.color} 10%, transparent)` }}
                            >
                                <f.icon className="w-6 h-6" style={{ color: f.color }} />
                            </div>
                            <h3 className="text-lg font-medium mb-2 text-primary">{f.title}</h3>
                            <p className="text-secondary text-sm leading-relaxed">{f.desc}</p>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
};

export default Differentiators;