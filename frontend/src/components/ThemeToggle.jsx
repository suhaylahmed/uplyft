import { Sun, Moon } from 'lucide-react';
import { useTheme } from '../hooks/useTheme';

export default function ThemeToggle() {
    const { isDark, toggleTheme } = useTheme();

    return (
        <button
            onClick={toggleTheme}
            className="relative flex items-center w-14 h-7 rounded-full transition-colors duration-300 focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--accent-primary)]"
            style={{
                background: isDark
                    ? 'linear-gradient(135deg, #1e293b, #2A1F3D)'
                    : 'linear-gradient(135deg, #eef7fb, #e2e8f0)',
                border: `1px solid ${isDark ? 'rgba(74, 147, 219, 0.3)' : 'rgba(30, 41, 59, 0.1)'}`,
            }}
            aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
            title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
        >
            <span
                className="absolute flex items-center justify-center w-5 h-5 rounded-full transition-all duration-300"
                style={{
                    left: isDark ? '1.75rem' : '0.2rem',
                    background: isDark
                        ? 'linear-gradient(135deg, #4a93db, #2563b8)'
                        : 'linear-gradient(135deg, #2563b8, #2563b8)',
                }}
            >
                {isDark ? (
                    <Moon size={12} className="text-white" />
                ) : (
                    <Sun size={12} className="text-white" />
                )}
            </span>
        </button>
    );
}
