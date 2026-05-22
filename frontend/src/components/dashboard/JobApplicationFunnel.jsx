import React from 'react';
import { TrendingUp, TrendingDown, Minus, ArrowRight, Lightbulb } from 'lucide-react';

/**
 * Job Application Funnel Component
 * Visualizes job search progress through pipeline stages
 */
const JobApplicationFunnel = ({ stages, insights }) => {
    const defaultStages = [
        { name: 'Applied', count: 12, trend: 'up', trendValue: 3 },
        { name: 'Screened', count: 5, trend: 'stable', trendValue: 0, conversion: 42 },
        { name: 'Interview', count: 2, trend: 'up', trendValue: 1, conversion: 40 },
        { name: 'Offer', count: 0, trend: 'stable', trendValue: 0, conversion: 0 },
    ];

    const funnelStages = stages || defaultStages;

    // Trend icon component
    const TrendIcon = ({ trend, value }) => {
        if (trend === 'up') {
            return (
                <span className="inline-flex items-center gap-1 text-green-600 text-sm">
                    <TrendingUp className="h-4 w-4" />
                    +{value}
                </span>
            );
        }
        if (trend === 'down') {
            return (
                <span className="inline-flex items-center gap-1 text-red-600 text-sm">
                    <TrendingDown className="h-4 w-4" />
                    {value}
                </span>
            );
        }
        return (
            <span className="inline-flex items-center gap-1 text-[var(--text-muted)] text-sm">
                <Minus className="h-4 w-4" />
                Stable
            </span>
        );
    };

    // Calculate max count for bar scaling
    const maxCount = Math.max(...funnelStages.map(s => s.count));

    return (
        <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-6">
            <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-semibold text-[var(--text-primary)]">Application Pipeline</h2>
                {insights && (
                    <span className="text-sm text-[var(--text-secondary)]">{insights}</span>
                )}
            </div>

            <div className="space-y-4">
                {funnelStages.map((stage, index) => {
                    const isLast = index === funnelStages.length - 1;
                    const barWidth = maxCount > 0 ? (stage.count / maxCount) * 100 : 0;

                    return (
                        <div key={stage.name} className="relative">
                            <div className="flex items-center gap-4">
                                {/* Stage bar */}
                                <div className="flex-1">
                                    <div className="flex items-center justify-between mb-2">
                                        <span className="font-medium text-[var(--text-primary)]">{stage.name}</span>
                                        <div className="flex items-center gap-3">
                                            <TrendIcon trend={stage.trend} value={stage.trendValue} />
                                            <span className="text-2xl font-bold text-[var(--text-primary)]">
                                                {stage.count}
                                            </span>
                                        </div>
                                    </div>

                                    {/* Progress bar */}
                                    <div className="h-3 bg-[var(--bg-elevated)] rounded-full overflow-hidden">
                                        <div
                                            className="h-full rounded-full transition-all duration-500"
                                            style={{
                                                width: `${Math.max(barWidth, 5)}%`,
                                                background: `linear-gradient(to right, #4a93db, #2563b8)`,
                                            }}
                                        />
                                    </div>

                                    {/* Conversion rate */}
                                    {stage.conversion > 0 && (
                                        <p className="text-xs text-[var(--text-secondary)] mt-1">
                                            {stage.conversion}% conversion from previous stage
                                        </p>
                                    )}
                                </div>

                                {/* Arrow to next stage */}
                                {!isLast && (
                                    <div className="flex-shrink-0 text-[var(--text-muted)]">
                                        <ArrowRight className="h-5 w-5" />
                                    </div>
                                )}
                            </div>
                        </div>
                    );
                })}
            </div>

            {/* Insight tip */}
            <div className="mt-6 p-4 bg-[var(--accent-primary)]/10 rounded-xl">
                <div className="flex items-start gap-3">
                    <Lightbulb className="w-5 h-5 text-[var(--accent-primary)] flex-shrink-0 mt-0.5" />
                    <div>
                        <p className="text-sm font-medium text-[var(--text-primary)]">
                            Your conversion from Applied → Screened is above average
                        </p>
                        <p className="text-sm text-[var(--accent-primary)] mt-1">
                            42% vs 28% average. Keep tailoring your resume for each application!
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default JobApplicationFunnel;