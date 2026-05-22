/**
 * Job parsing utilities
 * Exports URL extraction and content analysis
 */

import { extractJobTextFromUrl } from './extractJobTextFromUrl';
import { deriveBulletsFromJob } from './deriveBulletsFromText';

/**
 * Extract job description from URL
 * @param {string} url - Job posting URL
 * @returns {Promise<string>} - Extracted text
 * @throws {Error} - CORS_BLOCKED if fetch fails
 */
export const extractJobFromURL = extractJobTextFromUrl;

/**
 * Analyze job content and extract key points for display
 * @param {string} text - Job description text
 * @returns {string[]} - Array of bullet points
 */
export const analyzeJobContent = (text) => {
    return deriveBulletsFromJob(text);
};

export default {
    extractJobFromURL,
    analyzeJobContent,
};
