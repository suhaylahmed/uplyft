import React, { useEffect, useRef, useState } from 'react';
import { Check, Lock, Star } from 'lucide-react';
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import client from '../api/client';
import { CREDITS_ALLOCATION, CREDITS_PER_FEATURE, PRICING_DATA, TAILOR_IS_FREE } from '../config/pricing';
import { refreshAuthState } from '../lib/authSession';
import { useAppStore } from '../store/useAppStore';

const COUNTRY_TO_CURRENCY = {
    IN: 'INR',
    US: 'USD',
    GB: 'GBP',
    AU: 'AUD',
    CA: 'CAD',
    SG: 'SGD',
    AE: 'AED',
};

const EUR_COUNTRIES = ['DE', 'FR', 'IT', 'ES', 'NL', 'BE', 'AT', 'PT', 'FI', 'IE', 'GR', 'SE', 'DK', 'NO', 'PL', 'CZ', 'RO', 'HU', 'CH', 'LU'];
const RAZORPAY_SCRIPT_SRC = 'https://checkout.razorpay.com/v1/checkout.js';

const PLAN_ID_MAP = {
    Starter: 'starter',
    Pro: 'pro',
    Max: 'max',
};

const PACKS = [
    { id: 'pack_20', credits: 20, title: 'Starter pack' },
    { id: 'pack_60', credits: 60, title: 'Popular' },
    { id: 'pack_120', credits: 120, title: 'Power pack' },
    { id: 'pack_250', credits: 250, title: 'Pro pack' },
];

const getErrorMessage = (error, fallbackMessage) => (
    error?.response?.data?.detail
    || error?.message
    || fallbackMessage
);

const loadRazorpayCheckout = () => new Promise((resolve, reject) => {
    if (window.Razorpay) {
        resolve(window.Razorpay);
        return;
    }

    const existingScript = document.querySelector(`script[src="${RAZORPAY_SCRIPT_SRC}"]`);
    if (existingScript) {
        existingScript.addEventListener('load', () => resolve(window.Razorpay), { once: true });
        existingScript.addEventListener('error', () => reject(new Error('Failed to load Razorpay checkout.')), { once: true });
        return;
    }

    const script = document.createElement('script');
    script.src = RAZORPAY_SCRIPT_SRC;
    script.async = true;
    script.onload = () => resolve(window.Razorpay);
    script.onerror = () => reject(new Error('Failed to load Razorpay checkout.'));
    document.body.appendChild(script);
});

const CoinIcon = ({ className = 'w-[18px] h-[18px] text-[10px]' }) => (
    <div
        className={`rounded-full flex items-center justify-center text-white font-extrabold shrink-0 ${className}`}
        style={{
            background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
            boxShadow: '0 1px 3px rgba(245,158,11,0.3)',
        }}
    >
        ✦
    </div>
);

const Pricing = ({ standalone = false }) => {
    const location = useLocation();
    const navigate = useNavigate();
    const [searchParams, setSearchParams] = useSearchParams();
    const auth = useAppStore((state) => state.auth);
    const [billingCycle, setBillingCycle] = useState('monthly');
    const [currencyCode, setCurrencyCode] = useState('USD');
    const [countryName, setCountryName] = useState('United States');
    const [isLoading, setIsLoading] = useState(true);
    const [isCheckoutPending, setIsCheckoutPending] = useState(false);
    const [cardsVisible, setCardsVisible] = useState(false);
    const cardsGridRef = useRef(null);
    const autoStartHandledRef = useRef(false);

    const isAuthenticated = auth.isAuthenticated || Boolean(localStorage.getItem('authToken'));

    useEffect(() => {
        const detectCurrency = async () => {
            try {
                const now = Date.now();
                const cachedTs = localStorage.getItem('resumex_country_ts');
                const cachedCountry = localStorage.getItem('resumex_country');
                const cachedName = localStorage.getItem('resumex_country_name');

                if (cachedTs && cachedCountry && (now - parseInt(cachedTs, 10) < 24 * 60 * 60 * 1000)) {
                    setRegionData(cachedCountry, cachedName);
                    setIsLoading(false);
                    return;
                }

                const res = await fetch('https://ipapi.co/json/');
                const data = await res.json();

                if (data.country_code) {
                    localStorage.setItem('resumex_country', data.country_code);
                    localStorage.setItem('resumex_country_name', data.country_name || data.country_code);
                    localStorage.setItem('resumex_country_ts', now.toString());
                    setRegionData(data.country_code, data.country_name || data.country_code);
                } else {
                    setRegionData('US', 'United States');
                }
            } catch (error) {
                console.error('Failed to detect region', error);
                setRegionData('US', 'United States');
            }
            setIsLoading(false);
        };

        detectCurrency();
    }, []);

    useEffect(() => {
        const cycle = searchParams.get('billing_cycle');
        if (cycle === 'weekly' || cycle === 'monthly') {
            setBillingCycle(cycle);
        }
    }, [searchParams]);

    useEffect(() => {
        const el = cardsGridRef.current;
        if (!el) return;
        const observer = new IntersectionObserver(
            ([entry]) => { if (entry.isIntersecting) { setCardsVisible(true); observer.disconnect(); } },
            { threshold: 0.1 }
        );
        observer.observe(el);
        return () => observer.disconnect();
    }, []);

    useEffect(() => {
        if (location.pathname !== '/pricing') {
            return;
        }
        if (!isAuthenticated || isLoading || isCheckoutPending || autoStartHandledRef.current) {
            return;
        }
        if (searchParams.get('autostart') !== '1') {
            return;
        }

        const itemType = searchParams.get('item_type');
        const planName = searchParams.get('plan_name');
        const packId = searchParams.get('pack_id');
        const cycle = searchParams.get('billing_cycle');

        if (!itemType) {
            return;
        }

        autoStartHandledRef.current = true;
        handleCheckout({
            item_type: itemType,
            plan_name: planName || null,
            billing_cycle: cycle || null,
            pack_id: packId || null,
        }).finally(() => {
            const nextParams = new URLSearchParams(searchParams);
            nextParams.delete('autostart');
            setSearchParams(nextParams, { replace: true });
        });
    }, [isAuthenticated, isLoading, isCheckoutPending, location.pathname, searchParams]);

    const setRegionData = (code, name) => {
        let currency = 'USD';
        if (COUNTRY_TO_CURRENCY[code]) {
            currency = COUNTRY_TO_CURRENCY[code];
        } else if (EUR_COUNTRIES.includes(code)) {
            currency = 'EUR';
        }
        setCurrencyCode(currency);
        setCountryName(name);
    };

    const redirectToLoginWithIntent = (intent) => {
        const params = new URLSearchParams({ return_to: '/pricing' });
        Object.entries(intent).forEach(([key, value]) => {
            if (value) {
                params.set(key, value);
            }
        });
        navigate(`/login?${params.toString()}`);
    };

    const verifyRazorpayPayment = async (paymentResponse) => {
        const verifyResponse = await client.post(
            '/api/checkout/verify-razorpay-payment',
            paymentResponse,
        );
        return verifyResponse.data;
    };

    const pollRazorpayVerification = async (paymentResponse) => {
        for (let attempt = 0; attempt < 6; attempt += 1) {
            await new Promise((resolve) => setTimeout(resolve, 2500));
            const result = await verifyRazorpayPayment(paymentResponse);
            if (result.credited || result.already_processed || result.payment_status === 'captured') {
                return result;
            }
        }
        return null;
    };

    const launchRazorpayCheckout = async (sessionData) => {
        await loadRazorpayCheckout();

        const options = {
            key: sessionData.key_id,
            amount: sessionData.amount_in_cents_or_paise,
            currency: sessionData.currency,
            name: 'Uplyft',
            description: sessionData.description,
            image: '/llmonai-webbb.png',
            order_id: sessionData.order_id,
            prefill: {
                name: auth.name || localStorage.getItem('userName') || '',
                email: auth.email || localStorage.getItem('userEmail') || '',
            },
            theme: { color: '#4a93db' },
            modal: {
                confirm_close: true,
                ondismiss: () => setIsCheckoutPending(false),
            },
            handler: async (paymentResponse) => {
                try {
                    let result = await verifyRazorpayPayment(paymentResponse);
                    if (!result.credited && !result.already_processed && result.payment_status !== 'captured') {
                        const polledResult = await pollRazorpayVerification(paymentResponse);
                        if (polledResult) {
                            result = polledResult;
                        }
                    }

                    await refreshAuthState();

                    if (result?.credited || result?.already_processed) {
                        window.location.href = '/dashboard?payment_success=true';
                        return;
                    }

                    alert(result?.message || 'Payment verified, but fulfillment is still pending.');
                    window.location.href = '/dashboard';
                } catch (error) {
                    console.error('Razorpay verification failed:', error);
                    alert(getErrorMessage(
                        error,
                        'Payment completed, but verification is still pending. Please contact support with your payment ID.'
                    ));
                } finally {
                    setIsCheckoutPending(false);
                }
            },
        };

        const razorpay = new window.Razorpay(options);
        razorpay.on('payment.failed', (paymentError) => {
            console.error('Razorpay payment failed:', paymentError);
            setIsCheckoutPending(false);
            alert(
                paymentError?.error?.description
                || 'Payment failed. Please try again.'
            );
        });
        razorpay.open();
    };

    const handleCheckout = async (intent) => {
        if (!isAuthenticated) {
            redirectToLoginWithIntent(intent);
            return;
        }

        setIsCheckoutPending(true);
        try {
            const response = await client.post('/api/checkout/create-session', {
                ...intent,
                currency: currencyCode,
            });

            if (response.data.provider === 'razorpay') {
                await launchRazorpayCheckout(response.data);
                return;
            }

            throw new Error('Unsupported payment configuration.');
        } catch (error) {
            console.error('Checkout failed:', error);
            if (error?.status === 401 || error?.originalError?.response?.status === 401) {
                redirectToLoginWithIntent(intent);
                return;
            }
            alert(getErrorMessage(error, 'Failed to initiate payment. Please try again.'));
            setIsCheckoutPending(false);
        }
    };

    if (isLoading) {
        return (
            <div className="py-32 flex items-center justify-center gap-1.5">
                {[0, 1, 2].map((i) => (
                    <div
                        key={i}
                        className="w-1.5 h-1.5 rounded-full bg-[var(--accent-primary)] animate-pulse"
                        style={{ animationDelay: `${i * 150}ms` }}
                    />
                ))}
            </div>
        );
    }

    const currentPricing = PRICING_DATA[currencyCode] || PRICING_DATA.USD;
    const { currency, plans, packs } = currentPricing;

    const paidPlans = [
        {
            name: 'Starter',
            tagline: 'Light job seeker',
            credits: CREDITS_ALLOCATION[billingCycle].Starter,
            price: plans[billingCycle].Starter,
        },
        {
            name: 'Pro',
            tagline: 'Best for active applications',
            credits: CREDITS_ALLOCATION[billingCycle].Pro,
            price: plans[billingCycle].Pro,
            featured: true,
        },
        {
            name: 'Max',
            tagline: 'Heavy interview sprint',
            credits: CREDITS_ALLOCATION[billingCycle].Max,
            price: plans[billingCycle].Max,
        },
    ];

    const baseFeatures = [
        { name: 'AI Review', cost: CREDITS_PER_FEATURE.AI_REVIEW },
        { name: 'Enhance Resume', cost: CREDITS_PER_FEATURE.ENHANCE_RESUME },
        { name: 'Job Matches', cost: CREDITS_PER_FEATURE.JOB_MATCHES },
        { name: 'Resume Builder', cost: CREDITS_PER_FEATURE.RESUME_BUILDER },
        { name: 'Tailor to JD', cost: CREDITS_PER_FEATURE.TAILOR_TO_JD, paidOnly: !TAILOR_IS_FREE },
    ];

    return (
        <section
            id="pricing-section"
            className={`${standalone ? 'pt-12 pb-20' : 'py-24'} px-4 sm:px-6`}
            style={{ background: 'radial-gradient(ellipse 80% 400px at 50% 0%, rgba(74,147,219,0.04) 0%, transparent 100%)' }}
        >
            <div className="max-w-6xl mx-auto">

                {/* ── Header ─────────────────────────────────────────────── */}
                <div className="text-center mb-12">
                    <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold mb-4 border"
                        style={{ background: 'rgba(74,147,219,0.07)', borderColor: 'rgba(74,147,219,0.18)', color: 'var(--accent-primary)' }}>
                        ✦ Plans &amp; Pricing
                    </span>
                    <h2 className="text-4xl md:text-5xl font-bold text-[var(--text-primary)] mb-4 leading-tight">
                        Pay for what you use
                    </h2>
                    <p className="text-[var(--text-secondary)] max-w-md mx-auto mb-8">
                        {isAuthenticated
                            ? 'Credits never expire. Buy a plan or a one-time pack with Razorpay.'
                            : 'Sign in to get started. Features unlock immediately on purchase.'}
                        {' '}Prices shown for {countryName}.
                    </p>

                    {/* Billing toggle */}
                    <div className="inline-flex items-center p-1 rounded-full border" style={{ background: 'var(--bg-elevated)', borderColor: 'rgba(104,176,234,0.2)' }}>
                        <button
                            type="button"
                            onClick={() => setBillingCycle('weekly')}
                            className={`rounded-full px-5 py-2 text-sm font-semibold transition-all duration-200 ${
                                billingCycle === 'weekly'
                                    ? 'text-[var(--text-primary)]'
                                    : 'text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
                            }`}
                            style={billingCycle === 'weekly' ? { background: '#ffffff', boxShadow: '0 1px 4px rgba(74,147,219,0.1)' } : {}}
                        >
                            Weekly
                        </button>
                        <button
                            type="button"
                            onClick={() => setBillingCycle('monthly')}
                            className={`flex items-center gap-2 rounded-full px-5 py-2 text-sm font-semibold transition-all duration-200 ${
                                billingCycle === 'monthly'
                                    ? 'text-[var(--text-primary)]'
                                    : 'text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
                            }`}
                            style={billingCycle === 'monthly' ? { background: '#ffffff', boxShadow: '0 1px 4px rgba(74,147,219,0.1)' } : {}}
                        >
                            Monthly
                            <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold leading-none tabular-nums ${
                                billingCycle === 'monthly'
                                    ? 'bg-[var(--accent-primary)] text-white'
                                    : 'bg-[rgba(74,147,219,0.1)] text-[var(--accent-primary)]'
                            }`}>
                                −37%
                            </span>
                        </button>
                    </div>
                </div>

                {/* ── Plan Cards ─────────────────────────────────────────── */}
                <div ref={cardsGridRef} className={`grid gap-4 md:grid-cols-2 lg:grid-cols-4 items-end mb-6 ${cardsVisible ? 'cards-visible' : ''}`}>

                    {/* Free card */}
                    <div className="plan-card rounded-2xl border border-[var(--border-subtle)] p-6 flex flex-col" style={{ background: 'var(--bg-elevated)' }}>
                        <div className="flex-1 space-y-4">
                            <div>
                                <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-[var(--text-muted)]">Free</p>
                                <h3 className="mt-2 text-xl font-bold text-[var(--text-primary)]">Start exploring</h3>
                                <p className="mt-1 text-sm text-[var(--text-secondary)]">
                                    10 credits, one-time. No refresh.
                                </p>
                            </div>
                            <div>
                                <span className="text-3xl font-bold text-[var(--text-primary)]">{currency}0</span>
                                <p className="text-xs text-[var(--text-muted)] mt-0.5">forever free</p>
                            </div>
                            <div className="flex items-center gap-2 py-2.5 border-y border-[var(--border-subtle)]">
                                <CoinIcon className="w-5 h-5 text-xs" />
                                <span className="text-base font-bold text-[var(--text-primary)]">10</span>
                                <span className="text-sm text-[var(--text-muted)]">credits · lifetime</span>
                            </div>
                            <ul className="space-y-2.5">
                                {baseFeatures.map((feature) => (
                                    <li key={feature.name} className="flex items-center justify-between gap-2 text-sm">
                                        <span className="flex items-center gap-2 text-[var(--text-secondary)]">
                                            {feature.paidOnly
                                                ? <Lock className="h-3.5 w-3.5 text-[var(--text-muted)] shrink-0" />
                                                : <Check className="h-3.5 w-3.5 text-[var(--color-success)] shrink-0" />
                                            }
                                            {feature.name}
                                        </span>
                                        {feature.paidOnly
                                            ? <span className="text-[11px] text-[var(--text-muted)] shrink-0">Paid only</span>
                                            : (
                                                <span className="flex items-center gap-1 text-[var(--text-muted)] shrink-0">
                                                    {feature.cost > 0 && <CoinIcon className="w-3 h-3 text-[7px]" />}
                                                    <span className="text-xs">{feature.cost || 'Free'}</span>
                                                </span>
                                            )
                                        }
                                    </li>
                                ))}
                            </ul>
                        </div>
                        <a
                            href="/login"
                            className="mt-5 block text-center text-sm font-semibold text-[var(--accent-primary)] hover:underline underline-offset-2 transition-colors py-2"
                        >
                            Get started free →
                        </a>
                    </div>

                    {/* Paid plan cards */}
                    {paidPlans.map((plan) => {
                        if (plan.featured) {
                            return (
                                <div
                                    key={plan.name}
                                    className="plan-card gradient-border-animated rounded-2xl p-7 -mt-4 relative flex flex-col"
                                    style={{ background: 'linear-gradient(160deg, #eef6ff 0%, #daeeff 100%)' }}
                                >
                                    <div className="flex-1 space-y-4">
                                        <div className="flex items-start justify-between gap-3">
                                            <div>
                                                <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-[var(--accent-primary)]">{plan.name}</p>
                                                <h3 className="mt-2 text-xl font-bold text-[var(--text-primary)]">{plan.tagline}</h3>
                                            </div>
                                            <span className="badge-pulse inline-flex items-center gap-1 rounded-full bg-[var(--accent-primary)] px-2.5 py-1 text-[10px] font-bold text-white shrink-0">
                                                <Star className="h-3 w-3" fill="currentColor" />
                                                Popular
                                            </span>
                                        </div>
                                        <div>
                                            <span className="text-3xl font-bold text-[var(--text-primary)]">{currency}{plan.price}</span>
                                            <p className="text-xs text-[var(--text-muted)] mt-0.5">
                                                {currency}{(plan.price / plan.credits).toFixed(2)} per credit
                                            </p>
                                        </div>
                                        <div className="flex items-center gap-2 py-2.5 border-y border-[rgba(74,147,219,0.12)]">
                                            <CoinIcon className="w-5 h-5 text-xs" />
                                            <span className="text-base font-bold text-[var(--text-primary)]">{plan.credits}</span>
                                            <span className="text-sm text-[var(--text-muted)]">/ {billingCycle === 'weekly' ? 'week' : 'month'}</span>
                                        </div>
                                        <ul className="space-y-2.5">
                                            {baseFeatures.map((feature) => (
                                                <li key={`${plan.name}-${feature.name}`} className="flex items-center justify-between gap-2 text-sm">
                                                    <span className="flex items-center gap-2 text-[var(--text-primary)]">
                                                        <Check className="h-3.5 w-3.5 text-[var(--color-success)] shrink-0" />
                                                        {feature.name}
                                                    </span>
                                                    {feature.paidOnly
                                                        ? (
                                                            <span className="rounded-full bg-[rgba(26,158,96,0.1)] px-2 py-0.5 text-[10px] font-bold text-[var(--color-success)] shrink-0">
                                                                Unlocked
                                                            </span>
                                                        )
                                                        : (
                                                            <span className="flex items-center gap-1 text-[var(--text-muted)] shrink-0">
                                                                {feature.cost > 0 && <CoinIcon className="w-3 h-3 text-[7px]" />}
                                                                <span className="text-xs">{feature.cost || 'Free'}</span>
                                                            </span>
                                                        )
                                                    }
                                                </li>
                                            ))}
                                        </ul>
                                    </div>
                                    <button
                                        type="button"
                                        onClick={() => handleCheckout({
                                            item_type: 'plan',
                                            plan_name: PLAN_ID_MAP[plan.name],
                                            billing_cycle: billingCycle,
                                        })}
                                        disabled={isCheckoutPending}
                                        className="btn-primary cta-glow w-full mt-5 disabled:opacity-60 disabled:cursor-not-allowed"
                                    >
                                        {isCheckoutPending ? 'Starting checkout...' : `Choose ${plan.name}`}
                                    </button>
                                </div>
                            );
                        }

                        return (
                            <div
                                key={plan.name}
                                className="plan-card rounded-2xl border border-[var(--border-subtle)] bg-white p-6 flex flex-col"
                            >
                                <div className="flex-1 space-y-4">
                                    <div>
                                        <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-[var(--text-muted)]">{plan.name}</p>
                                        <h3 className="mt-2 text-xl font-bold text-[var(--text-primary)]">{plan.tagline}</h3>
                                    </div>
                                    <div>
                                        <span className="text-3xl font-bold text-[var(--text-primary)]">{currency}{plan.price}</span>
                                        <p className="text-xs text-[var(--text-muted)] mt-0.5">
                                            {currency}{(plan.price / plan.credits).toFixed(2)} per credit
                                        </p>
                                    </div>
                                    <div className="flex items-center gap-2 py-2.5 border-y border-[var(--border-subtle)]">
                                        <CoinIcon className="w-5 h-5 text-xs" />
                                        <span className="text-base font-bold text-[var(--text-primary)]">{plan.credits}</span>
                                        <span className="text-sm text-[var(--text-muted)]">/ {billingCycle === 'weekly' ? 'week' : 'month'}</span>
                                    </div>
                                    <ul className="space-y-2.5">
                                        {baseFeatures.map((feature) => (
                                            <li key={`${plan.name}-${feature.name}`} className="flex items-center justify-between gap-2 text-sm">
                                                <span className="flex items-center gap-2 text-[var(--text-primary)]">
                                                    <Check className="h-3.5 w-3.5 text-[var(--color-success)] shrink-0" />
                                                    {feature.name}
                                                </span>
                                                {feature.paidOnly
                                                    ? (
                                                        <span className="rounded-full bg-[rgba(26,158,96,0.1)] px-2 py-0.5 text-[10px] font-bold text-[var(--color-success)] shrink-0">
                                                            Unlocked
                                                        </span>
                                                    )
                                                    : (
                                                        <span className="flex items-center gap-1 text-[var(--text-muted)] shrink-0">
                                                            {feature.cost > 0 && <CoinIcon className="w-3 h-3 text-[7px]" />}
                                                            <span className="text-xs">{feature.cost || 'Free'}</span>
                                                        </span>
                                                    )
                                                }
                                            </li>
                                        ))}
                                    </ul>
                                </div>
                                <button
                                    type="button"
                                    onClick={() => handleCheckout({
                                        item_type: 'plan',
                                        plan_name: PLAN_ID_MAP[plan.name],
                                        billing_cycle: billingCycle,
                                    })}
                                    disabled={isCheckoutPending}
                                    className="btn-primary w-full mt-5 disabled:opacity-60 disabled:cursor-not-allowed"
                                >
                                    {isCheckoutPending ? 'Starting checkout...' : `Choose ${plan.name}`}
                                </button>
                            </div>
                        );
                    })}
                </div>

                {/* ── Credit Packs ───────────────────────────────────────── */}
                <div className="rounded-2xl border border-[var(--border-subtle)] bg-white overflow-hidden">
                    <div className="px-7 py-5 border-b border-[var(--border-subtle)] flex items-center justify-between gap-4">
                        <div>
                            <div className="flex items-center gap-2 mb-1">
                                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold border"
                                    style={{ background: 'rgba(74,147,219,0.06)', borderColor: 'rgba(74,147,219,0.16)', color: 'var(--accent-primary)' }}>
                                    ✦ One-time packs
                                </span>
                            </div>
                            <h3 className="text-lg font-bold text-[var(--text-primary)]">Credit packs</h3>
                            <p className="text-sm text-[var(--text-secondary)] mt-0.5">
                                No subscription, no auto-renewal. Pack credits also keep paid features active while they last.
                            </p>
                        </div>
                    </div>
                    <div className="p-5 grid grid-cols-2 lg:grid-cols-4 gap-4">
                        {PACKS.map((pack) => {
                            const priceInfo = packs[pack.credits];
                            return (
                                <div
                                    key={pack.id}
                                    className="rounded-xl border border-[var(--border-subtle)] p-5 flex flex-col gap-3"
                                >
                                    <div className="flex items-start justify-between gap-2">
                                        <div style={{ filter: 'drop-shadow(0 2px 6px rgba(245,158,11,0.3))' }}>
                                            <CoinIcon className="w-8 h-8 text-sm" />
                                        </div>
                                        {priceInfo?.badge && (
                                            <span className="text-[10px] font-bold text-[var(--accent-primary)] bg-[rgba(74,147,219,0.07)] border border-[rgba(74,147,219,0.15)] px-2 py-0.5 rounded-full whitespace-nowrap">
                                                {priceInfo.badge}
                                            </span>
                                        )}
                                    </div>
                                    <div>
                                        <div className="text-2xl font-bold text-[var(--text-primary)]">{pack.credits}</div>
                                        <div className="text-xs text-[var(--text-muted)]">credits</div>
                                    </div>
                                    <div>
                                        <div className="text-lg font-bold text-[var(--text-primary)]">{currency}{priceInfo?.price}</div>
                                        <div className="text-xs text-[var(--text-muted)]">
                                            {currency}{(priceInfo?.price / pack.credits).toFixed(2)} / credit
                                        </div>
                                    </div>
                                    <button
                                        type="button"
                                        onClick={() => handleCheckout({
                                            item_type: 'credits',
                                            pack_id: pack.id,
                                        })}
                                        disabled={isCheckoutPending}
                                        className="btn-secondary w-full mt-auto disabled:opacity-60 disabled:cursor-not-allowed"
                                    >
                                        {isCheckoutPending ? 'Starting...' : 'Buy credits'}
                                    </button>
                                </div>
                            );
                        })}
                    </div>
                </div>

            </div>
        </section>
    );
};

export default Pricing;
