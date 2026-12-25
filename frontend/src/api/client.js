import axios from 'axios';
import { TAILOR_IS_FREE } from '../config/pricing';

/**
 * Single source of truth for API base URL
 * In production, VITE_API_BASE_URL must be set (e.g., https://rizzumex-production.up.railway.app)
 * No localhost fallback in production to prevent runtime errors
 */
function resolveApiBaseUrl() {
    const raw = (import.meta.env.VITE_API_BASE_URL || '').trim();
    // Guard against comma-separated URLs from misconfigured env vars
    if (raw.includes(',')) {
        const urls = raw.split(',').map(u => u.trim()).filter(Boolean);
        const picked = import.meta.env.DEV
            ? urls.find(u => u.includes('localhost')) || urls[0]
            : urls.find(u => !u.includes('localhost')) || urls[0];
        console.warn('[API] VITE_API_BASE_URL contained multiple URLs, using:', picked);
        return picked.replace(/\/$/, '');
    }
    return raw.replace(/\/$/, '');
}

export const API_BASE_URL = resolveApiBaseUrl();

// Development-only logging to verify API_BASE_URL
if (import.meta.env.DEV) {
    console.log('[API] API_BASE_URL:', API_BASE_URL || '(empty - relative URLs will be used)');
}

// ── Backend warm-up (handles Render free tier cold start) ─────────────────────
// Pings /health on page load so the server starts waking up immediately.
// This runs silently in the background — no UI impact.
let _backendReady = false;

export async function warmUpBackend() {
    if (_backendReady || !API_BASE_URL) return;
    try {
        const res = await fetch(`${API_BASE_URL}/health`, { method: 'GET', mode: 'cors' });
        if (res.ok) _backendReady = true;
    } catch {
        // Server is still waking up — that's fine, retries will handle it
    }
}

// Fire warm-up immediately on import (runs once when app loads)
warmUpBackend();

// ── Retry-aware fetch wrapper ─────────────────────────────────────────────────
// Automatically retries on 502 (Bad Gateway) which happens during Render cold starts.

const RETRY_STATUS_CODES = [502, 503, 504];
const MAX_RETRIES = 3;
const INITIAL_RETRY_DELAY_MS = 2000;

/**
 * fetch() wrapper that retries on 502/503/504 with exponential backoff.
 * Use this instead of raw fetch() for all API calls.
 *
 * @param {string} url - Request URL
 * @param {RequestInit} options - fetch options
 * @param {number} [retries=3] - Max retries
 * @returns {Promise<Response>}
 */
export async function fetchWithRetry(url, options = {}, retries = MAX_RETRIES) {
    let lastError;
    for (let attempt = 0; attempt <= retries; attempt++) {
        try {
            const response = await fetch(url, options);
            if (RETRY_STATUS_CODES.includes(response.status) && attempt < retries) {
                const delay = INITIAL_RETRY_DELAY_MS * Math.pow(2, attempt);
                console.warn(
                    `[API] Got ${response.status}, retrying in ${delay}ms (attempt ${attempt + 1}/${retries})...`
                );
                await new Promise((r) => setTimeout(r, delay));
                continue;
            }
            return response;
        } catch (err) {
            lastError = err;
            if (attempt < retries) {
                const delay = INITIAL_RETRY_DELAY_MS * Math.pow(2, attempt);
                console.warn(
                    `[API] Network error, retrying in ${delay}ms (attempt ${attempt + 1}/${retries})...`
                );
                await new Promise((r) => setTimeout(r, delay));
            }
        }
    }
    throw lastError;
}

/**
 * Axios client configured with environment variables
 */
const client = axios.create({
    baseURL: API_BASE_URL,
    timeout: parseInt(import.meta.env.VITE_REQUEST_TIMEOUT_MS || '60000', 10),
    headers: {
        'Accept': 'application/json',
    },
});

/**
 * Request interceptor for logging and token injection
 */
client.interceptors.request.use(
    (config) => {
        // Add auth token if available
        const authToken = localStorage.getItem('authToken');
        if (authToken) {
            config.headers.Authorization = `Bearer ${authToken}`;
        }
        return config;
    },
    (error) => {
        return Promise.reject(error);
    }
);

// Credit-consuming endpoints matched via axios interceptor.
// Only endpoints called through the axios `client` are caught here.
// Endpoints using raw fetchWithRetry dispatch events manually in their components.
const CREDIT_COST_ROUTES = [
    { path: '/enhance/field', cost: 3 },        // Enhance Field (axios)
    { path: '/jobs/find-matching', cost: 2 },   // Job Matches (axios)
];

// Paths that should NEVER trigger credit deduction (even if they match a prefix)
const CREDIT_EXEMPT_PATHS = [
    '/analyze/save-tailored',
    '/resume-builder/resume',
    '/resume-builder/state',
    '/resume-builder/templates',
];

/**
 * Response interceptor — retries 502/503/504 automatically, normalizes errors.
 * Also triggers credit deduction animation on successful credit-consuming calls.
 */
client.interceptors.response.use(
    (response) => {
        const url = response.config?.url || '';
        const method = (response.config?.method || '').toLowerCase();

        // Only POST/PUT requests consume credits
        if (method !== 'post' && method !== 'put') return response;

        // Skip exempt paths
        if (CREDIT_EXEMPT_PATHS.some(exempt => url.includes(exempt))) return response;

        // Check explicit routes first
        for (const route of CREDIT_COST_ROUTES) {
            if (url.includes(route.path)) {
                window.dispatchEvent(
                    new CustomEvent('credit-deduction', { detail: { cost: route.cost } })
                );
                return response;
            }
        }

        // Match the main /analyze endpoint (exact — not sub-paths like /analyze/save-tailored)
        if (!TAILOR_IS_FREE && (url === '/analyze' || url.endsWith('/analyze'))) {
            window.dispatchEvent(
                new CustomEvent('credit-deduction', { detail: { cost: 4 } })
            );
        }

        return response;
    },
    async (error) => {
        const config = error.config;

        // Retry on 502/503/504 (cold-start errors) up to MAX_RETRIES times
        if (
            error.response &&
            RETRY_STATUS_CODES.includes(error.response.status) &&
            (!config._retryCount || config._retryCount < MAX_RETRIES)
        ) {
            config._retryCount = (config._retryCount || 0) + 1;
            const delay = INITIAL_RETRY_DELAY_MS * Math.pow(2, config._retryCount - 1);
            console.warn(
                `[API] Got ${error.response.status}, retrying in ${delay}ms (attempt ${config._retryCount}/${MAX_RETRIES})...`
            );
            await new Promise((r) => setTimeout(r, delay));
            return client(config);
        }

        // Normalize errors into user-friendly messages
        let message = 'An unexpected error occurred';

        if (error.response) {
            switch (error.response.status) {
                case 400:
                    message = error.response.data?.detail || "Oops! Something wasn't quite right with that request. Please check and try again.";
                    break;
                case 401:
                    message = 'Please sign in to continue.';
                    break;
                case 402: {
                    const detail = error.response.data?.detail || {};
                    window.dispatchEvent(
                        new CustomEvent('insufficient-credits', {
                            detail: {
                                required: detail.required || 0,
                                available: detail.available || 0,
                                feature: detail.feature || 'This feature',
                            },
                        })
                    );
                    message = "You've run out of credits. Please try again later or top up to continue!";
                    break;
                }
                case 403:
                    message = error.response.data?.detail || 'This feature is part of our premium plan. Upgrade to unlock it!';
                    break;
                case 404:
                    message = "We couldn't find what you were looking for.";
                    break;
                case 422:
                    message = "Something's not quite right with the information provided. Please check and try again.";
                    break;
                case 500:
                    message = 'Something went wrong on our end. Please try again later.';
                    break;
                case 502:
                case 503:
                case 504:
                    message = error.response.data?.detail || error.response.data?.message || 'Our server is taking a quick nap. It should be back in 30-60 seconds!';
                    break;
                default:
                    message = error.response.data?.message || 'Oops! Something went wrong. Please try again.';
            }
        } else if (error.request) {
            message = 'Unable to reach server. Please check your connection.';
        } else if (error.code === 'ECONNABORTED') {
            message = 'Request timed out. Please try again.';
        }

        return Promise.reject({
            originalError: error,
            message,
            status: error.response?.status,
        });
    }
);

export default client;
