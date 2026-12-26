import { countResumeSections } from './resumeBuilderData.js';

/**
 * Resume Transfer Utility
 * Handles transferring optimized resume from /tailor-resume to /resume-builder
 * Uses localStorage for persistence across page refreshes
 */

const STORAGE_KEY = 'resumex_optimized_resume';
const STORAGE_VERSION = '1.0';

/**
 * Save optimized resume to localStorage for transfer to resume builder
 * @param {string} resumeText - The optimized resume text
 * @param {Object} metadata - Additional metadata (jobTitle, company, matchScore, timestamp)
 */
export const saveOptimizedResume = (resumeText, metadata = {}) => {
    try {
        if (!resumeText || typeof resumeText !== 'string') {
            throw new Error('Invalid resume text');
        }

        const data = {
            version: STORAGE_VERSION,
            resumeText: resumeText.trim(),
            metadata: {
                ...metadata,
                savedAt: new Date().toISOString(),
            },
        };

        localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
        return { success: true };
    } catch (error) {
        console.error('Failed to save optimized resume:', error);
        return { success: false, error: error.message };
    }
};

/**
 * Retrieve optimized resume from localStorage
 * @returns {Object|null} - The stored resume data or null if not found/expired
 */
export const getOptimizedResume = () => {
    try {
        const stored = localStorage.getItem(STORAGE_KEY);
        if (!stored) return null;

        const data = JSON.parse(stored);

        // Validate version
        if (data.version !== STORAGE_VERSION) {
            console.warn('Resume transfer version mismatch, clearing old data');
            clearOptimizedResume();
            return null;
        }

        // Check expiration (24 hours)
        const savedAt = new Date(data.metadata?.savedAt);
        const now = new Date();
        const hoursDiff = (now - savedAt) / (1000 * 60 * 60);

        if (hoursDiff > 24) {
            console.log('Optimized resume expired, clearing old data');
            clearOptimizedResume();
            return null;
        }

        return data;
    } catch (error) {
        console.error('Failed to retrieve optimized resume:', error);
        clearOptimizedResume();
        return null;
    }
};

/**
 * Clear optimized resume from localStorage
 */
export const clearOptimizedResume = () => {
    try {
        localStorage.removeItem(STORAGE_KEY);
    } catch (error) {
        console.error('Failed to clear optimized resume:', error);
    }
};

/**
 * Check if there's a pending optimized resume transfer
 * @returns {boolean}
 */
export const hasOptimizedResume = () => {
    return getOptimizedResume() !== null;
};

/**
 * Check if resume builder has existing draft
 * @returns {boolean}
 */
export const hasExistingDraft = () => {
    try {
        // Check if there's saved resume data in localStorage (different key)
        const savedResume = localStorage.getItem('resume_builder_draft');
        if (savedResume) {
            const data = JSON.parse(savedResume);
            // Check if it has meaningful content
            return data.hasContent ?? Boolean(data.contact?.name || data.experience?.length || data.education?.length);
        }
        return false;
    } catch {
        return false;
    }
};

/**
 * Save draft indicator to detect existing drafts
 * @param {Object} resumeData - The resume builder state
 */
export const saveDraftIndicator = (resumeData) => {
    try {
        if (!resumeData) return;
        localStorage.setItem('resume_builder_draft', JSON.stringify({
            hasContent: Object.values(resumeData.contact ?? {}).some((value) => value?.trim()) || countResumeSections(resumeData) > 0,
            savedAt: new Date().toISOString(),
        }));
    } catch (error) {
        console.error('Failed to save draft indicator:', error);
    }
};

/**
 * Mark optimized resume as consumed (after successful load)
 */
export const markResumeAsConsumed = () => {
    try {
        const data = getOptimizedResume();
        if (data) {
            data.metadata.consumed = true;
            data.metadata.consumedAt = new Date().toISOString();
            localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
        }
    } catch (error) {
        console.error('Failed to mark resume as consumed:', error);
    }
};

/**
 * Check if the optimized resume has already been consumed
 * @returns {boolean}
 */
export const isResumeConsumed = () => {
    const data = getOptimizedResume();
    return data?.metadata?.consumed === true;
};
