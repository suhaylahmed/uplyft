import React, { useEffect, useState, useRef } from 'react';
import { FileText, Palette, Code, Eye, CheckCircle, Loader2, AlertCircle } from 'lucide-react';

const STEPS = [
    { key: 'extracting', label: 'Extracting Content', icon: FileText, description: 'Reading your resume and extracting every detail...' },
    { key: 'analyzing', label: 'Analyzing Design', icon: Palette, description: 'Understanding the target layout, colors, and typography...' },
    { key: 'generating', label: 'Generating Template', icon: Code, description: 'Building a pixel-perfect HTML+CSS template...' },
    { key: 'rendering', label: 'Rendering Preview', icon: Eye, description: 'Merging your content into the design template...' },
];

/**
 * ProcessingStep — Animated pipeline progress
 */
const ProcessingStep = ({ status }) => {
    const currentStep = status?.step || 'queued';
    const progress = status?.progress || 0;
    const failed = status?.status === 'failed';
    const error = status?.error;

    const getStepState = (stepKey) => {
        const stepIndex = STEPS.findIndex(s => s.key === stepKey);
        const currentIndex = STEPS.findIndex(s => s.key === currentStep);

        if (failed) {
            if (stepIndex <= currentIndex) return stepIndex === currentIndex ? 'failed' : 'done';
            return 'pending';
        }
        if (currentStep === 'done') return 'done';
        if (stepIndex < currentIndex) return 'done';
        if (stepIndex === currentIndex) return 'active';
        return 'pending';
    };

    return (
        <div className="max-w-2xl mx-auto px-4 py-16 animate-fade-up">
            <div className="text-center mb-12">
                <h2 className="text-2xl font-bold text-primary mb-2">
                    {failed ? 'Processing Failed' : 'Creating Your Resume'}
                </h2>
                <p className="text-secondary">
                    {failed ? 'Something went wrong during processing.' : 'This usually takes 30–60 seconds'}
                </p>
            </div>

            {/* Progress bar */}
            <div className="w-full h-2 bg-[var(--bg-elevated)] rounded-full mb-10 overflow-hidden">
                <div
                    className={`h-full rounded-full transition-all duration-700 ease-out ${failed
                            ? 'bg-red-400'
                            : ''
                        }`}
                    style={{ width: `${progress}%`, ...(!failed && { background: 'linear-gradient(to right, #4a93db, #2563b8, #2563b8)' }) }}
                />
            </div>

            {/* Steps */}
            <div className="space-y-4">
                {STEPS.map((step) => {
                    const state = getStepState(step.key);
                    const Icon = step.icon;

                    return (
                        <div
                            key={step.key}
                            className={`flex items-center gap-4 p-4 rounded-xl transition-all duration-500
                                ${state === 'active' ? 'bg-[var(--bg-elevated)]/70 border border-[var(--border-active)]' : ''}
                                ${state === 'done' ? 'bg-green-50/50 border border-green-200/50' : ''}
                                ${state === 'failed' ? 'bg-red-50/70 border border-red-200' : ''}
                                ${state === 'pending' ? 'opacity-40' : ''}
                            `}
                        >
                            {/* Icon */}
                            <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0
                                ${state === 'active' ? 'bg-[var(--bg-elevated)] text-[var(--accent-primary)]' : ''}
                                ${state === 'done' ? 'bg-green-100 text-green-500' : ''}
                                ${state === 'failed' ? 'bg-red-100 text-red-500' : ''}
                                ${state === 'pending' ? 'bg-[var(--bg-elevated)] text-[var(--text-muted)]' : ''}
                            `}>
                                {state === 'done' ? <CheckCircle size={20} /> :
                                    state === 'active' ? <Loader2 size={20} className="animate-spin" /> :
                                        state === 'failed' ? <AlertCircle size={20} /> :
                                            <Icon size={20} />}
                            </div>

                            {/* Text */}
                            <div className="flex-1">
                                <p className={`font-medium ${state === 'active' ? 'text-[var(--accent-primary)]' :
                                        state === 'done' ? 'text-green-700' :
                                            state === 'failed' ? 'text-red-700' :
                                                'text-[var(--text-muted)]'
                                    }`}>
                                    {step.label}
                                </p>
                                {(state === 'active' || state === 'failed') && (
                                    <p className="text-sm text-secondary mt-0.5">
                                        {state === 'failed' ? error : step.description}
                                    </p>
                                )}
                            </div>
                        </div>
                    );
                })}
            </div>

            {/* Error message */}
            {failed && error && (
                <div className="mt-8 p-4 rounded-xl bg-red-50 border border-red-200 text-red-600 text-sm text-center">
                    {error}
                </div>
            )}
        </div>
    );
};

export default ProcessingStep;
