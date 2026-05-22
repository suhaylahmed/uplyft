import React, { useEffect } from 'react';
import { Check, X, AlertTriangle, Info } from 'lucide-react';

/**
 * Toast notification component
 */
const Toast = ({ message, type = 'info', onClose, duration = 5000 }) => {
    useEffect(() => {
        const timer = setTimeout(() => {
            onClose();
        }, duration);
        return () => clearTimeout(timer);
    }, [onClose, duration]);

    const bgColor = {
        success: 'bg-green-50 border-green-200 text-green-700',
        error: 'bg-red-50 border-red-200 text-red-700',
        warning: 'bg-amber-50 border-amber-200 text-amber-700',
        info: 'bg-[var(--bg-elevated)] border-[var(--border-active)] text-[var(--accent-primary)]',
    };

    const iconMap = {
        success: <Check className="w-5 h-5" />,
        error: <X className="w-5 h-5" />,
        warning: <AlertTriangle className="w-5 h-5" />,
        info: <Info className="w-5 h-5" />,
    };

    return (
        <div className="fixed top-4 right-4 z-50 animate-scale-in">
            <div className={`flex items-center gap-3 px-4 py-3 rounded-xl border ${bgColor[type]}`}>
                {iconMap[type]}
                <p className="text-sm font-medium">{message}</p>
                <button
                    onClick={onClose}
                    className="ml-2 opacity-60 hover:opacity-100 transition-opacity"
                >
                    <X className="w-4 h-4" />
                </button>
            </div>
        </div>
    );
};

export default Toast;
