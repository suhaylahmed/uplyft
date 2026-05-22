import client from './client';
import endpoints from './endpoints';

/**
 * Analyze resume against job description
 *
 * @param {File} resumeFile - The resume file (PDF or DOCX)
 * @param {string} jobUrl - Job posting URL (optional)
 * @param {string} jobText - Job description text (optional)
 * @returns {Promise<{data: AnalysisResponse, warning?: string}>}
 */
export const analyzeResumeJob = async (resumeFile, jobUrl = '', jobText = '', saveResume = false, resumeName = '') => {
    // Build multipart form data for real backend request
    const formData = new FormData();
    formData.append('resume_file', resumeFile);

    // Only append job_url if it has non-whitespace content
    if (jobUrl && jobUrl.trim()) {
        formData.append('job_url', jobUrl.trim());
    }

    // Only append job_text if it has non-whitespace content
    if (jobText && jobText.trim()) {
        formData.append('job_text', jobText.trim());
    }

    // Add save_resume flag and name if user is authenticated
    const authToken = localStorage.getItem('authToken');
    if (authToken && saveResume) {
        formData.append('save_resume', 'true');
        formData.append('resume_name', resumeName || resumeFile.name);
    }

    try {
        const response = await client.post(endpoints.analyze, formData);

        return {
            data: response.data,
            warning: null,
        };
    } catch (error) {
        console.error('Backend request failed:', error);
        throw error;
    }
};

/**
 * Download resume as PDF
 *
 * @param {string} resumeText - The resume text content
 * @returns {Promise<Blob>}
 */
export const downloadResumePDF = async (resumeText) => {
    try {
        const response = await client.post(
            '/download/resume-pdf',
            { resume_text: resumeText },
            { responseType: 'blob' }
        );
        return response.data;
    } catch (error) {
        console.error('Failed to download resume PDF:', error);
        throw error;
    }
};

/**
 * Download cover letter as PDF
 *
 * @param {string} coverLetterText - The cover letter text content
 * @returns {Promise<Blob>}
 */
export const downloadCoverLetterPDF = async (coverLetterText) => {
    try {
        const response = await client.post(
            '/download/cover-letter-pdf',
            { cover_letter_text: coverLetterText },
            { responseType: 'blob' }
        );
        return response.data;
    } catch (error) {
        console.error('Failed to download cover letter PDF:', error);
        throw error;
    }
};

/**
 * Check if backend is reachable
 * @returns {Promise<boolean>}
 */
export const checkBackendHealth = async () => {
    try {
        await client.get('/health');
        return true;
    } catch {
        return false;
    }
};

/**
 * Get user statistics from the backend
 * @returns {Promise<UserStats>}
 */
export const getUserStats = async () => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get('/auth/stats', {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to fetch user stats:', error);
        // Return default values if endpoint doesn't exist yet
        return {
            resumes_generated: 0,
            cover_letters_generated: 0,
            reviews_done: 0,
            recent_documents: [],
        };
    }
};

/**
 * Track a user activity (resume generation, cover letter, review)
 * @param {string} activityType - Type of activity: 'resume', 'cover_letter', 'review'
 * @param {Object} metadata - Additional metadata about the activity
 * @returns {Promise<void>}
 */
export const trackUserActivity = async (activityType, metadata = {}) => {
    try {
        const authToken = localStorage.getItem('authToken');
        await client.post('/auth/track-activity', {
            activity_type: activityType,
            metadata,
        }, {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
    } catch (error) {
        // Silently fail - tracking is not critical
        console.warn('Failed to track activity:', error);
    }
};

/**
 * Save a tailored resume version
 * @param {string} resumeId - Original resume ID
 * @param {string} tailoredContent - Tailored resume content
 * @param {string} jobTitle - Job title
 * @param {string} company - Company name
 * @param {number} matchScore - Match score
 * @returns {Promise<Object>}
 */
export const saveTailoredResume = async (resumeId, tailoredContent, jobTitle, company, matchScore) => {
    try {
        const formData = new FormData();
        formData.append('resume_id', resumeId);
        formData.append('tailored_content', tailoredContent);
        if (jobTitle) formData.append('job_title', jobTitle);
        if (company) formData.append('company', company);
        if (matchScore) formData.append('match_score', matchScore);

        const response = await client.post('/analyze/save-tailored', formData);
        return response.data;
    } catch (error) {
        console.error('Failed to save tailored resume:', error);
        throw error;
    }
};

/**
 * Phase 2: Tailor resume with user-selected keywords
 *
 * @param {File} resumeFile - The resume file
 * @param {string} jobDescription - Full JD text
 * @param {string[]} selectedKeywords - Keywords user selected
 * @param {string} enhancementMode - 'keywords_grammar' or 'full'
 * @param {string[]} matchedSkills - Skills from Phase 1
 * @param {number} matchScore - Score from Phase 1
 * @returns {Promise<{data: TailorWithKeywordsResponse}>}
 */
export const tailorWithKeywords = async (
    resumeFile,
    jobDescription,
    selectedKeywords,
    enhancementMode = 'keywords_grammar',
    matchedSkills = [],
    matchScore = 0
) => {
    const formData = new FormData();
    formData.append('resume_file', resumeFile);
    formData.append('job_description', jobDescription);
    formData.append('selected_keywords', JSON.stringify(selectedKeywords));
    formData.append('enhancement_mode', enhancementMode);
    formData.append('matched_skills', JSON.stringify(matchedSkills));
    formData.append('match_score', matchScore.toString());

    try {
        const response = await client.post('/analyze/tailor-with-keywords', formData);
        return { data: response.data };
    } catch (error) {
        console.error('Tailor with keywords failed:', error);
        throw error;
    }
};

/**
 * Let AI decide which keywords user likely possesses
 *
 * @param {File} resumeFile - The resume file
 * @param {string[]} missingKeywords - Keywords to evaluate
 * @returns {Promise<{selected_keywords: string[], reasoning: object}>}
 */
export const autoSelectKeywords = async (resumeFile, missingKeywords) => {
    const formData = new FormData();
    formData.append('resume_file', resumeFile);
    formData.append('missing_keywords', JSON.stringify(missingKeywords));

    try {
        const response = await client.post('/analyze/auto-select-keywords', formData);
        return response.data;
    } catch (error) {
        console.error('Auto-select keywords failed:', error);
        throw error;
    }
};

export default {
    analyzeResumeJob,
    downloadResumePDF,
    downloadCoverLetterPDF,
    checkBackendHealth,
    getUserStats,
    trackUserActivity,
    saveTailoredResume,
    tailorWithKeywords,
    autoSelectKeywords,
};
