import React, { useState, useEffect } from 'react';

const MatchScore = ({ score }) => {
    const [animatedScore, setAnimatedScore] = useState(0);

    useEffect(() => {
        let current = 0;
        const timer = setInterval(() => {
            if (current < score) {
                current += 1;
                setAnimatedScore(current);
            } else {
                clearInterval(timer);
            }
        }, 20);
        return () => clearInterval(timer);
    }, [score]);

    const circumference = 2 * Math.PI * 90;
    const offset = circumference - (animatedScore / 100) * circumference;

    return (
        <div className="flex flex-col items-center">
            <div className="relative w-48 h-48">
                <svg className="transform -rotate-90 w-48 h-48">
                    <circle cx="96" cy="96" r="90" stroke="#F0F0F0" strokeWidth="12" fill="none" />
                    <circle
                        cx="96"
                        cy="96"
                        r="90"
                        stroke="url(#scoreGradient)"
                        strokeWidth="12"
                        fill="none"
                        strokeDasharray={circumference}
                        strokeDashoffset={offset}
                        strokeLinecap="round"
                        className="transition-all duration-1000"
                    />
                    <defs>
                        <linearGradient id="scoreGradient" x1="0%" y1="0%" x2="100%" y2="100%">
                            <stop offset="0%" stopColor="#68b0ea" />
                            <stop offset="100%" stopColor="#4a93db" />
                        </linearGradient>
                    </defs>
                </svg>
                <div className="absolute inset-0 flex items-center justify-center">
                    <div className="text-center">
                        <div className="text-5xl font-bold text-primary">{animatedScore}%</div>
                        <div className="text-sm text-muted">Match Score</div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default MatchScore;