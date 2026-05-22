import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import Logo from '../components/Logo';

const API_BASE = import.meta.env.VITE_API_URL || '';

const SUBJECTS = [
    'General Inquiry',
    'Technical Support',
    'Billing & Payments',
    'Feature Request',
    'Partnership',
    'Other',
];

const ContactPage = () => {
    const [form, setForm] = useState({ name: '', email: '', subject: 'General Inquiry', message: '' });
    const [status, setStatus] = useState('idle'); // idle | loading | success | error
    const [errorMsg, setErrorMsg] = useState('');

    const handleChange = (e) => {
        setForm(prev => ({ ...prev, [e.target.name]: e.target.value }));
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setStatus('loading');
        setErrorMsg('');
        try {
            const res = await fetch(`${API_BASE}/api/contact/`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(form),
            });
            if (!res.ok) {
                const data = await res.json().catch(() => ({}));
                throw new Error(data.detail || 'Something went wrong. Please try again.');
            }
            setStatus('success');
        } catch (err) {
            setErrorMsg(err.message);
            setStatus('error');
        }
    };

    const inputClass = "w-full px-4 py-3 rounded-xl border text-sm outline-none transition-all duration-200 bg-white/60 focus:bg-white";
    const inputStyle = { borderColor: 'rgba(74,147,219,0.25)', color: 'var(--text-primary)' };
    const inputFocusStyle = { borderColor: 'rgba(74,147,219,0.6)', boxShadow: '0 0 0 3px rgba(74,147,219,0.12)' };

    return (
        <div className="min-h-screen" style={{
            background: 'linear-gradient(180deg, #a8d4f0 0%, #c8e8f8 8%, #dff0fb 25%, #f2f9fe 50%, #fafdff 75%, #ffffff 100%)'
        }}>
            {/* Navbar strip */}
            <div className="sticky top-0 z-50 border-b" style={{
                backgroundColor: 'rgba(255,255,255,0.65)',
                backdropFilter: 'blur(16px)',
                WebkitBackdropFilter: 'blur(16px)',
                borderColor: 'rgba(104,176,234,0.2)'
            }}>
                <div className="max-w-6xl mx-auto px-6 h-20 flex items-center justify-between">
                    <Logo />
                    <NavLink
                        to="/"
                        className="text-sm font-medium transition-colors"
                        style={{ color: 'var(--text-muted)' }}
                    >
                        ← Back to Home
                    </NavLink>
                </div>
            </div>

            <div className="max-w-2xl mx-auto px-6 py-20">
                {/* Header */}
                <div className="text-center mb-12">
                    <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full border mb-6" style={{
                        borderColor: 'rgba(74,147,219,0.3)',
                        backgroundColor: 'rgba(74,147,219,0.06)'
                    }}>
                        <span className="text-xs font-semibold uppercase tracking-widest" style={{ color: 'var(--accent-primary)' }}>Get in Touch</span>
                    </div>
                    <h1 className="text-4xl font-bold mb-4" style={{ color: '#0f2040' }}>
                        We'd love to hear from you
                    </h1>
                    <p className="text-base" style={{ color: 'var(--text-muted)' }}>
                        Have a question, feedback, or just want to say hello? Drop us a message and we'll get back to you within 24 hours.
                    </p>
                </div>

                {status === 'success' ? (
                    <div className="rounded-2xl border p-10 text-center" style={{
                        backgroundColor: 'rgba(255,255,255,0.7)',
                        backdropFilter: 'blur(12px)',
                        borderColor: 'rgba(74,147,219,0.2)'
                    }}>
                        <div className="w-16 h-16 rounded-full flex items-center justify-center mx-auto mb-5" style={{ backgroundColor: 'rgba(74,147,219,0.1)' }}>
                            <svg xmlns="http://www.w3.org/2000/svg" className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor" style={{ color: 'var(--accent-primary)' }}>
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                            </svg>
                        </div>
                        <h2 className="text-2xl font-bold mb-2" style={{ color: '#0f2040' }}>Message sent!</h2>
                        <p className="mb-6" style={{ color: 'var(--text-muted)' }}>
                            Thanks for reaching out. We'll get back to you within 24 hours.
                        </p>
                        <button
                            onClick={() => { setStatus('idle'); setForm({ name: '', email: '', subject: 'General Inquiry', message: '' }); }}
                            className="btn-secondary px-6 py-2.5 text-sm"
                        >
                            Send another message
                        </button>
                    </div>
                ) : (
                    <form
                        onSubmit={handleSubmit}
                        className="rounded-2xl border p-8 sm:p-10 space-y-5"
                        style={{
                            backgroundColor: 'rgba(255,255,255,0.7)',
                            backdropFilter: 'blur(12px)',
                            borderColor: 'rgba(74,147,219,0.2)'
                        }}
                    >
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
                            <div>
                                <label className="block text-xs font-semibold mb-1.5 uppercase tracking-wide" style={{ color: 'var(--text-muted)' }}>
                                    Your Name
                                </label>
                                <input
                                    type="text"
                                    name="name"
                                    required
                                    placeholder="Jane Smith"
                                    value={form.name}
                                    onChange={handleChange}
                                    className={inputClass}
                                    style={inputStyle}
                                    onFocus={e => Object.assign(e.target.style, inputFocusStyle)}
                                    onBlur={e => Object.assign(e.target.style, inputStyle)}
                                />
                            </div>
                            <div>
                                <label className="block text-xs font-semibold mb-1.5 uppercase tracking-wide" style={{ color: 'var(--text-muted)' }}>
                                    Email Address
                                </label>
                                <input
                                    type="email"
                                    name="email"
                                    required
                                    placeholder="jane@example.com"
                                    value={form.email}
                                    onChange={handleChange}
                                    className={inputClass}
                                    style={inputStyle}
                                    onFocus={e => Object.assign(e.target.style, inputFocusStyle)}
                                    onBlur={e => Object.assign(e.target.style, inputStyle)}
                                />
                            </div>
                        </div>

                        <div>
                            <label className="block text-xs font-semibold mb-1.5 uppercase tracking-wide" style={{ color: 'var(--text-muted)' }}>
                                Subject
                            </label>
                            <select
                                name="subject"
                                value={form.subject}
                                onChange={handleChange}
                                className={inputClass}
                                style={inputStyle}
                                onFocus={e => Object.assign(e.target.style, inputFocusStyle)}
                                onBlur={e => Object.assign(e.target.style, inputStyle)}
                            >
                                {SUBJECTS.map(s => <option key={s} value={s}>{s}</option>)}
                            </select>
                        </div>

                        <div>
                            <label className="block text-xs font-semibold mb-1.5 uppercase tracking-wide" style={{ color: 'var(--text-muted)' }}>
                                Message
                            </label>
                            <textarea
                                name="message"
                                required
                                rows={5}
                                placeholder="Tell us what's on your mind..."
                                value={form.message}
                                onChange={handleChange}
                                className={`${inputClass} resize-none`}
                                style={inputStyle}
                                onFocus={e => Object.assign(e.target.style, inputFocusStyle)}
                                onBlur={e => Object.assign(e.target.style, inputStyle)}
                            />
                        </div>

                        {status === 'error' && (
                            <p className="text-sm rounded-lg px-4 py-3 border" style={{
                                color: '#b91c1c',
                                backgroundColor: 'rgba(239,68,68,0.06)',
                                borderColor: 'rgba(239,68,68,0.2)'
                            }}>
                                {errorMsg}
                            </p>
                        )}

                        <button
                            type="submit"
                            disabled={status === 'loading'}
                            className="btn-primary w-full py-3.5 text-base font-semibold flex items-center justify-center gap-2"
                        >
                            {status === 'loading' ? (
                                <>
                                    <svg className="animate-spin h-4 w-4" fill="none" viewBox="0 0 24 24">
                                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                                    </svg>
                                    Sending...
                                </>
                            ) : 'Send Message'}
                        </button>
                    </form>
                )}

                {/* Contact info strip */}
                <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-6 text-sm" style={{ color: 'var(--text-muted)' }}>
                    <span>Or reach us directly:</span>
                    <a href="mailto:support@uplyft.ai" className="font-medium transition-colors hover:text-[var(--accent-primary)]">
                        support@uplyft.ai
                    </a>
                </div>
            </div>
        </div>
    );
};

export default ContactPage;
