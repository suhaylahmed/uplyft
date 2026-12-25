const planStyles = {
    free:    { label: 'Free',    bg: 'rgba(74,147,219,0.1)',  color: '#4a93db',  border: 'rgba(74,147,219,0.25)' },
    starter: { label: 'Starter', bg: 'rgba(16,185,129,0.1)',  color: '#059669',  border: 'rgba(16,185,129,0.25)' },
    pro:     { label: 'Pro',     bg: 'rgba(139,92,246,0.1)',  color: '#7c3aed',  border: 'rgba(139,92,246,0.25)' },
    max:     { label: 'Max',     bg: 'rgba(245,158,11,0.12)', color: '#d97706',  border: 'rgba(245,158,11,0.3)'  },
};

const WelcomeHero = ({ userName, plan = 'free', billingCycle, showPlan = true }) => {
    const tier = planStyles[plan?.toLowerCase()] ?? planStyles.free;
    const cycleLabel = billingCycle === 'weekly' ? 'Weekly' : billingCycle === 'monthly' ? 'Monthly' : null;

    return (
        <div className="bg-[var(--bg-secondary)] border border-[var(--border-subtle)] rounded-2xl p-5 lg:p-6 flex flex-col justify-center min-h-[120px]">
            <p className="text-[13px] text-[var(--text-muted)]">Welcome back,</p>
            <div className="flex items-center gap-2 mt-0.5 flex-wrap">
                <h1 className="text-3xl lg:text-4xl font-bold bg-gradient-to-r from-[var(--accent-primary)] to-[var(--accent-deep)] bg-clip-text text-transparent">
                    {userName || 'User'}
                </h1>
                {showPlan && <div className="flex items-center gap-1.5">
                    <span
                        className="text-[11px] font-semibold px-2 py-0.5 rounded-full border"
                        style={{ background: tier.bg, color: tier.color, borderColor: tier.border }}
                    >
                        {tier.label}
                    </span>
                    {cycleLabel && (
                        <span
                            className="text-[10px] font-medium px-1.5 py-0.5 rounded-full border"
                            style={{ background: 'rgba(0,0,0,0.04)', color: 'var(--text-muted)', borderColor: 'var(--border-subtle)' }}
                        >
                            {cycleLabel}
                        </span>
                    )}
                </div>}
            </div>
        </div>
    );
};

export default WelcomeHero;
