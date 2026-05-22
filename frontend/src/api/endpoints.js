import { API_BASE_URL } from './client';

/**
 * API endpoint configuration from environment variables
 */
const endpoints = {
    analyze: (import.meta.env.VITE_ANALYZE_ENDPOINT || '/analyze').replace(/\/$/, ''),
};

/**
 * Get the full URL for an endpoint
 * @param {string} endpoint - The endpoint path
 * @returns {string} - Full URL
 */
export const getEndpointUrl = (endpoint) => {
    return `${API_BASE_URL}${endpoint}`;
};

export default endpoints;
