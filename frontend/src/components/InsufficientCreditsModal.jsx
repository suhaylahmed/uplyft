import React from 'react';

/**
 * Modal shown when a feature returns 402 insufficient_credits.
 * Displays required vs available credits and links to pricing page.
 */
const InsufficientCreditsModal = ({ isOpen, onClose, required, available, feature }) => {
    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 z-[100] flex items-center justify-center">
            {/* Backdrop */}
            <div className="absolute inset-0 bg-black/40 backdrop-blur-sm" onClick={onClose} />

            {/* Modal */}
            <div className="relative bg-white rounded-2xl p-8 max-w-md w-full mx-4 shadow-xl border border-[#e8ecf1]">
                <div className="text-center">
                    {/* Icon */}
                    <div className="w-14 h-14 mx-auto mb-4 rounded-full bg-red-50 flex items-center justify-center">
                        <span className="text-2xl">⚡</span>
                    </div>

                    <h3 className="text-xl font-bold text-[#1a1a2e] mb-2">You're out of credits for now</h3>

                    <p className="text-[#64748b] text-sm mb-6">
                        <strong>{feature}</strong> needs <strong>{required} credits</strong>. You currently have <strong>{available}</strong>. Try again later or top up to keep going!
                    </p>

                    {/* Credit comparison */}
                    <div className="flex items-center justify-center gap-6 mb-8">
                        <div className="text-center">
                            <div className="text-2xl font-bold text-red-500">{available}</div>
                            <div className="text-xs text-[#94a3b8] font-medium">Available</div>
                        </div>
                        <div className="text-[#e8ecf1] text-2xl">→</div>
                        <div className="text-center">
                            <div className="text-2xl font-bold text-[#4a93db]">{required}</div>
                            <div className="text-xs text-[#94a3b8] font-medium">Required</div>
                        </div>
                    </div>

                    {/* Actions */}
                    <div className="flex gap-3">
                        <button
                            onClick={onClose}
                            className="flex-1 py-2.5 rounded-xl text-sm font-medium border border-[#e8ecf1] text-[#64748b] hover:bg-[#f7f8fa] transition-colors"
                        >
                            Dismiss
                        </button>
                        <button
                            onClick={() => { window.location.href = '/pricing'; }}
                            className="flex-1 py-2.5 rounded-xl text-sm font-semibold text-white transition-colors"
                            style={{ background: 'linear-gradient(135deg, #4a93db, #2563b8)' }}
                        >
                            Get More Credits
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default InsufficientCreditsModal;
