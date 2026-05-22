/**
 * Attempt to extract job description text from a URL
 * Note: This will likely be blocked by CORS for most job sites
 * Backend scraper will handle this in production
 * 
 * @param {string} url - Job posting URL
 * @returns {Promise<string>} - Extracted job text
 * @throws {Error} - CORS_BLOCKED error if fetch fails
 */
export const extractJobTextFromUrl = async (url) => {
    try {
        // Attempt direct fetch (will likely fail due to CORS)
        const response = await fetch(url, {
            mode: 'cors',
            headers: {
                'Accept': 'text/html,application/xhtml+xml',
            },
        });

        if (!response.ok) {
            throw new Error('CORS_BLOCKED');
        }

        const html = await response.text();

        // Basic text extraction from HTML
        const parser = new DOMParser();
        const doc = parser.parseFromString(html, 'text/html');

        // Remove script and style elements
        doc.querySelectorAll('script, style, nav, header, footer').forEach(el => el.remove());

        // Get main content text
        const mainContent = doc.querySelector('main, article, .job-description, .description, [class*="job"], [class*="description"]');
        const text = (mainContent || doc.body).textContent || '';

        // Clean up whitespace
        return text.replace(/\s+/g, ' ').trim();

    } catch (error) {
        // Most job sites will block due to CORS
        const corsError = new Error('CORS_BLOCKED');
        corsError.originalError = error;
        corsError.userMessage = 'URL parsing requires backend scraper (CORS restricted). Please paste the job description instead.';
        throw corsError;
    }
};

export default extractJobTextFromUrl;
