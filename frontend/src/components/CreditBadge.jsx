import React, { useState, useEffect, useRef } from 'react';
import { useAppStore } from '../store/useAppStore';

/**
 * Minimalist credit badge with slot-machine digit-roll animation.
 * Sits in the Navbar next to the user avatar.
 */
const CreditBadge = () => {
    const balance = useAppStore((s) => s.credits.balance);
    const isAnimating = useAppStore((s) => s.credits.isAnimating);
    const pendingDeduction = useAppStore((s) => s.credits.pendingDeduction);
    const completeCreditDeduction = useAppStore((s) => s.completeCreditDeduction);
    const startCreditDeduction = useAppStore((s) => s.startCreditDeduction);

    const [displayValue, setDisplayValue] = useState(balance);
    const [isDeducting, setIsDeducting] = useState(false);
    const [floatText, setFloatText] = useState(null);
    const animFrameRef = useRef(null);

    // Sync display when balance changes without animation
    useEffect(() => {
        if (!isAnimating) {
            setDisplayValue(balance);
        }
    }, [balance, isAnimating]);

    // Listen for credit-deduction events from API interceptor
    useEffect(() => {
        const handler = (e) => {
            const { cost } = e.detail;
            if (balance > 0) {
                startCreditDeduction(cost);
            }
        };
        window.addEventListener('credit-deduction', handler);
        return () => window.removeEventListener('credit-deduction', handler);
    }, [balance, startCreditDeduction]);

    // Slot-machine animation
    useEffect(() => {
        if (!isAnimating || !pendingDeduction) return;

        const { amount } = pendingDeduction;
        const startVal = displayValue;
        const endVal = startVal - amount;
        const duration = 800;
        const startTime = Date.now();

        setIsDeducting(true);
        setFloatText(`-${amount}`);

        const step = () => {
            const elapsed = Date.now() - startTime;
            const progress = Math.min(elapsed / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3); // ease-out cubic
            const current = Math.round(startVal - amount * eased);
            setDisplayValue(current);

            if (progress < 1) {
                animFrameRef.current = requestAnimationFrame(step);
            } else {
                setDisplayValue(endVal);
                setTimeout(() => {
                    setIsDeducting(false);
                    setFloatText(null);
                    completeCreditDeduction();
                }, 300);
            }
        };

        animFrameRef.current = requestAnimationFrame(step);
        return () => {
            if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
        };
    }, [isAnimating, pendingDeduction]);

    const digits = String(Math.max(0, displayValue)).split('');

    return (
        <div
            className="relative flex items-center gap-1.5 px-3 py-1.5 rounded-full transition-all duration-300 border"
            style={{
                background: isDeducting ? '#fff8eb' : '#f7f8fa',
                borderColor: isDeducting ? '#f0d68a' : '#e8ecf1',
            }}
        >
            {/* Coin icon */}
            <div
                className="w-[18px] h-[18px] rounded-full flex items-center justify-center text-[10px] text-white font-extrabold"
                style={{
                    background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                    boxShadow: '0 1px 3px rgba(245,158,11,0.3)',
                }}
            >
                ✦
            </div>

            {/* Digit slots */}
            <div className="flex items-center" style={{ fontVariantNumeric: 'tabular-nums' }}>
                {digits.map((d, i) => (
                    <div key={i} className="w-[9px] h-[20px] overflow-hidden relative">
                        <div
                            className="flex flex-col absolute top-0 left-0 w-full"
                            style={{
                                transform: `translateY(-${parseInt(d) * 20}px)`,
                                transition: isDeducting
                                    ? `transform 0.5s cubic-bezier(0.3, 0.9, 0.3, 1) ${i * 80}ms`
                                    : 'none',
                            }}
                        >
                            {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => (
                                <span
                                    key={n}
                                    className="h-[20px] leading-[20px] block text-center font-semibold text-sm"
                                    style={{ color: '#1a1a2e' }}
                                >
                                    {n}
                                </span>
                            ))}
                        </div>
                    </div>
                ))}
            </div>

            {/* Label */}
            <span className="text-[11px] font-medium ml-0.5" style={{ color: '#94a3b8' }}>
                cr
            </span>

            {/* Low balance warning */}
            {displayValue <= 5 && displayValue > 0 && (
                <span className="absolute -bottom-4 left-1/2 -translate-x-1/2 text-[9px] font-semibold text-red-400 whitespace-nowrap">
                    low balance
                </span>
            )}

            {/* Floating deduction text */}
            {floatText && (
                <span
                    className="absolute -top-2 -right-8 text-xs font-bold text-red-500 pointer-events-none"
                    style={{
                        animation: 'creditFloatUp 1s ease-out forwards',
                    }}
                >
                    {floatText}
                </span>
            )}

            {/* Keyframe animation */}
            <style>{`
                @keyframes creditFloatUp {
                    0% { opacity: 1; transform: translateY(0); }
                    60% { opacity: 0.9; transform: translateY(-20px); }
                    100% { opacity: 0; transform: translateY(-32px); }
                }
            `}</style>
        </div>
    );
};

export default CreditBadge;
