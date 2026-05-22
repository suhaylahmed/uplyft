import { Flame } from 'lucide-react';

const StreakCard = ({ days, isActive }) => {
    return (
        <div className="bg-[rgba(217,119,6,0.04)] border border-[rgba(217,119,6,0.15)] rounded-2xl p-4 text-center flex flex-col justify-center min-h-[120px]">
            <p className="text-[10px] text-[var(--accent-amber)] flex items-center justify-center gap-1 uppercase tracking-wide"><Flame className="w-3 h-3 text-[var(--accent-amber)]" /> Streak</p>
            <p className="text-[28px] font-bold text-[var(--accent-amber)] mt-1">{days || 0}</p>
            <p className="text-[9px] text-[var(--text-secondary)]">{isActive ? 'days active' : 'start today!'}</p>
        </div>
    );
};

export default StreakCard;
