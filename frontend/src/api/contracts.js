/**
 * API Response Contracts (JSDoc Type Definitions)
 * These types match the expected backend response schema
 */

/**
 * @typedef {Object} GapAnalysis
 * @property {string[]} skills - Skills to learn
 * @property {string[]} certifications - Recommended certifications
 * @property {string[]} projects - Suggested portfolio projects
 * @property {ResourceItem[]} resources - Learning resources
 */

/**
 * @typedef {Object} ResourceItem
 * @property {string} name - Resource name
 * @property {string} url - Resource URL
 * @property {string} type - Resource type (course, tutorial, book, etc.)
 */

/**
 * @typedef {Object} InterviewQuestion
 * @property {string} question - The interview question
 * @property {string} category - Question category (Technical, Behavioral, etc.)
 * @property {string} skill - Related skill
 */

/**
 * @typedef {Object} SampleResume
 * @property {string} title - Resume title/label
 * @property {string} description - Brief description
 * @property {string} template_url - Template download/view URL
 */

/**
 * @typedef {Object} SkillToLearn
 * @property {string} name - Skill name
 * @property {string} priority - Priority level (High, Medium, Low)
 * @property {ResourceItem[]} resources - Learning resources for this skill
 */

/**
 * @typedef {Object} AnalysisResponse
 * @property {number} match_score - Score from 0-100
 * @property {string[]} matched_skills - Skills found in both resume and job
 * @property {string[]} missing_skills - Skills required but not in resume
 * @property {GapAnalysis} gap_analysis - Detailed gap analysis
 * @property {string[]} ats_keywords - ATS-optimized keywords
 * @property {string} resume_rewrite - AI-tailored resume content
 * @property {string} cover_letter - Generated cover letter
 * @property {InterviewQuestion[]} interview_questions - Likely interview questions
 * @property {SampleResume[]} sample_resumes - Sample resume templates
 */

/**
 * @typedef {Object} AnalyzeRequest
 * @property {File} resume_file - Uploaded resume file (PDF/DOCX)
 * @property {string} [job_url] - Job posting URL (optional)
 * @property {string} [job_text] - Job description text (optional)
 */

/**
 * Validate response matches expected schema
 * @param {Object} response - Response to validate
 * @returns {boolean} - Whether response is valid
 */
export const validateResponse = (response) => {
    if (!response) return false;

    const required = [
        'match_score',
        'matched_skills',
        'missing_skills',
        'gap_analysis',
        'ats_keywords',
        'resume_rewrite',
        'cover_letter',
        'interview_questions',
        'sample_resumes'
    ];

    return required.every(key => key in response);
};

export default {
    validateResponse,
};
