import { useState, useEffect, useCallback } from 'react';

const GENERAL_TIPS = [
  "Rate your resume weekly to discover new ATS keywords",
  "Tailoring your resume to a JD boosts interview callbacks by 3x",
  "Use STAR+R to structure compelling interview answers",
  "Enhance your resume after every major career update",
  "Job matches improve with a detailed, up-to-date resume",
  "ATS systems rank keyword-matched resumes higher",
  "Quantify achievements — numbers catch recruiter attention",
  "Keep your resume under 2 pages for most roles",
];

const FEATURE_TIPS = {
  enhance: [
    "We scan for missing ATS keywords and add them naturally",
    "Action verbs like 'led' and 'optimized' strengthen impact",
    "Grammar fixes alone can lift your ATS score by 10%",
  ],
  rate: [
    "Your score reflects real-time market keyword trends",
    "Check the Skills Gap tab to find high-demand skills",
    "Re-rate after enhancing to track your improvement",
  ],
  tailor: [
    "Each tailored resume targets one specific role precisely",
    "Missing skills are flagged so you can address gaps",
    "Interview prep questions are generated from the JD",
  ],
  jobs: [
    "Filters like job type and work mode narrow your search",
    "Click any job to see a detailed match breakdown",
    "Search across multiple countries for remote roles",
  ],
};

const FEATURE_HEADINGS = {
  enhance: "We're enhancing your resume",
  rate: "We're analyzing your resume",
  tailor: "We're tailoring your resume to the job",
  jobs: "We're finding the best jobs for you",
};

const TIP_INTERVAL_MS = 8000;
const FADE_DURATION_MS = 500;

export default function LoadingTipsOverlay({ isVisible, feature = 'enhance' }) {
  const [tipIndex, setTipIndex] = useState(0);
  const [isFading, setIsFading] = useState(false);

  const tips = [
    ...GENERAL_TIPS,
    ...(FEATURE_TIPS[feature] || []),
  ];

  const cycleTip = useCallback(() => {
    setIsFading(true);
    setTimeout(() => {
      setTipIndex((prev) => (prev + 1) % tips.length);
      setIsFading(false);
    }, FADE_DURATION_MS);
  }, [tips.length]);

  useEffect(() => {
    if (!isVisible) {
      setTipIndex(0);
      setIsFading(false);
      return;
    }
    const interval = setInterval(cycleTip, TIP_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [isVisible, cycleTip]);

  if (!isVisible) return null;

  return (
    <div className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="bg-[var(--bg-secondary)] rounded-2xl border border-[var(--border-subtle)] shadow-xl max-w-md w-[90%] p-8 text-center">
        {/* Orbital spinner */}
        <div className="relative w-16 h-16 mx-auto mb-6">
          <div className="absolute inset-0 rounded-full border-2 border-[var(--border-subtle)]" />
          <div className="absolute inset-0 rounded-full border-2 border-transparent border-t-[var(--accent-primary)] animate-spin" />
          <div
            className="absolute inset-[6px] rounded-full border-2 border-transparent border-t-[var(--accent-deep)] animate-spin"
            style={{ animationDuration: '1.5s', animationDirection: 'reverse' }}
          />
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="w-2 h-2 rounded-full bg-[var(--accent-primary)] loading-pulse" />
          </div>
        </div>

        {/* Heading */}
        <h3 className="text-lg font-semibold text-[var(--text-primary)] mb-4">
          {FEATURE_HEADINGS[feature] || 'Processing your request'}
        </h3>

        {/* Tip */}
        <p
          className={`text-[var(--text-secondary)] text-sm leading-relaxed min-h-[40px] flex items-center justify-center transition-opacity duration-500 ${
            isFading ? 'opacity-0' : 'opacity-100'
          }`}
        >
          {tips[tipIndex]}
        </p>

        {/* Dot indicators */}
        <div className="flex items-center justify-center gap-1.5 mt-4 mb-5">
          {tips.map((_, i) => (
            <div
              key={i}
              className={`w-1.5 h-1.5 rounded-full transition-all duration-300 ${
                i === tipIndex
                  ? 'bg-[var(--accent-primary)] w-3'
                  : 'bg-[var(--border-subtle)]'
              }`}
            />
          ))}
        </div>

        {/* Warning */}
        <div className="pt-4 border-t border-[var(--border-subtle)]">
          <p className="text-[var(--text-muted)] text-xs">
            Please don't close this page — this may take up to 30 seconds
          </p>
        </div>
      </div>
    </div>
  );
}
