import React, { useState } from 'react';
import { GoogleLogin } from '@react-oauth/google';
import { useNavigate, Link, useSearchParams } from 'react-router-dom';
import { fetchWithRetry, API_BASE_URL } from '../api/client';
import { applyAuthPayload } from '../lib/authSession';

/**
 * Login Page - Dedicated authentication page with Google OAuth only
 */
const LoginPage = () => {
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState(null);

    const buildPostLoginDestination = () => {
        const returnTo = searchParams.get('return_to') || '/dashboard';
        const params = new URLSearchParams();

        ['item_type', 'plan_name', 'billing_cycle', 'pack_id'].forEach((key) => {
            const value = searchParams.get(key);
            if (value) {
                params.set(key, value);
            }
        });

        if ([...params.keys()].length > 0) {
            params.set('autostart', '1');
        }

        const query = params.toString();
        return query ? `${returnTo}?${query}` : returnTo;
    };

    const handleGoogleSuccess = async (credentialResponse) => {
        setIsLoading(true);
        setError(null);

        try {
            const apiUrl = `${API_BASE_URL}/api/auth/google`;

            const response = await fetchWithRetry(apiUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    credential: credentialResponse.credential,
                }),
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({ error: 'Unknown error' }));
                throw new Error(errorData.detail || "We couldn't sign you in. Please try again.");
            }

            const data = await response.json();
            localStorage.setItem('authToken', data.token);
            applyAuthPayload(data);
            navigate(buildPostLoginDestination(), { replace: true });
        } catch (err) {
            console.error('Google auth error:', err);
            // fetch() rejects with a TypeError when the server can't be reached at all
            setError(err instanceof TypeError
                ? "We can't reach our server right now. Please try again in a minute."
                : err.message || 'Authentication failed. Please try again.');
        } finally {
            setIsLoading(false);
        }
    };

    const handleGoogleError = () => {
        setError('Google sign in failed. Please try again.');
    };

    return (
        <div className="min-h-screen bg-[var(--bg-primary)] flex items-center justify-center px-4">
            <div className="max-w-md w-full">
                {/* Back to Home */}
                <div className="mb-8">
                    <Link to="/" className="text-secondary hover:text-primary transition-colors flex items-center gap-2">
                        <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                            <path fillRule="evenodd" d="M9.707 16.707a1 1 0 01-1.414 0l-6-6a1 1 0 010-1.414l6-6a1 1 0 011.414 1.414L5.414 9H17a1 1 0 110 2H5.414l4.293 4.293a1 1 0 010 1.414z" clipRule="evenodd" />
                        </svg>
                        Back to Home
                    </Link>
                </div>

                {/* Login Card */}
                <div className="bg-[var(--bg-secondary)] rounded-2xl p-8 border border-borderLight">
                    {/* Header */}
                    <div className="text-center mb-8">
                        <h1 className="text-3xl font-semibold text-[var(--text-primary)] mb-2">
                            Welcome Back
                        </h1>
                        <p className="text-secondary">
                            Sign in to optimize your resume
                        </p>
                    </div>

                    {/* Error Message */}
                    {error && (
                        <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-xl text-red-600 text-sm">
                            {error}
                        </div>
                    )}

                    {/* Google Sign In */}
                    <div className="space-y-4">
                        <div className="flex justify-center">
                            <GoogleLogin
                                onSuccess={handleGoogleSuccess}
                                onError={handleGoogleError}
                                useOneTap
                                theme="outline"
                                size="large"
                                text="signin_with"
                                shape="rectangular"
                                width="300"
                            />
                        </div>

                        {/* Loading State */}
                        {isLoading && (
                            <div className="text-center py-4">
                                <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-[#4a93db]"></div>
                                <p className="mt-2 text-secondary text-sm">Signing you in...</p>
                            </div>
                        )}
                    </div>

                    {/* Divider */}
                    <div className="relative my-8">
                        <div className="absolute inset-0 flex items-center">
                            <div className="w-full border-t border-[var(--border-subtle)]"></div>
                        </div>
                        <div className="relative flex justify-center text-sm">
                            <span className="px-4 bg-[var(--bg-secondary)] text-secondary">Secure authentication</span>
                        </div>
                    </div>

                    {/* Info */}
                    <div className="text-center text-sm text-secondary">
                        <p>By signing in, you agree to our</p>
                        <p className="mt-1">
                            <a href="#" className="text-[var(--accent-primary)] hover:underline">Terms of Service</a>
                            {' '}and{' '}
                            <a href="#" className="text-[var(--accent-primary)] hover:underline">Privacy Policy</a>
                        </p>
                    </div>
                </div>

                {/* Footer */}
                <div className="mt-8 text-center">
                    <p className="text-secondary text-sm">
                        Need help?{' '}
                        <a href="#" className="text-[var(--accent-primary)] hover:underline font-medium">
                            Contact Support
                        </a>
                    </p>
                </div>
            </div>
        </div>
    );
};

export default LoginPage;
