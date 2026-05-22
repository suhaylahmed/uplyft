/**
 * Derive meaningful bullet points from raw text
 * Used for both resume and job description parsing visualization
 */

// Common section headers for resumes
const RESUME_SECTIONS = [
    'experience', 'work experience', 'professional experience', 'employment',
    'education', 'academic', 'qualifications',
    'skills', 'technical skills', 'core competencies', 'technologies',
    'projects', 'portfolio', 'achievements',
    'certifications', 'certificates', 'licenses',
    'summary', 'objective', 'profile', 'about'
];

// Common section headers for job descriptions
const JOB_SECTIONS = [
    'responsibilities', 'duties', 'what you\'ll do', 'role',
    'requirements', 'qualifications', 'what we\'re looking for', 'must have',
    'nice to have', 'preferred', 'bonus',
    'skills', 'technologies', 'tech stack',
    'benefits', 'perks', 'what we offer',
    'about us', 'about the company', 'who we are'
];

// Common technical skills to detect
const TECH_SKILLS = [
    'javascript', 'typescript', 'python', 'java', 'c++', 'c#', 'go', 'rust', 'ruby', 'php',
    'react', 'vue', 'angular', 'svelte', 'next.js', 'nuxt', 'node.js', 'express', 'fastapi', 'django', 'flask',
    'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform', 'jenkins', 'github actions',
    'mongodb', 'postgresql', 'mysql', 'redis', 'elasticsearch', 'dynamodb',
    'graphql', 'rest', 'api', 'microservices', 'serverless',
    'git', 'ci/cd', 'agile', 'scrum', 'jira', 'confluence',
    'html', 'css', 'sass', 'tailwind', 'bootstrap',
    'machine learning', 'ai', 'data science', 'nlp', 'computer vision'
];

/**
 * Extract skills mentioned in text
 * @param {string} text - Text to analyze
 * @returns {string[]} - Array of detected skills
 */
export const extractSkills = (text) => {
    const lowerText = text.toLowerCase();
    return TECH_SKILLS.filter(skill =>
        lowerText.includes(skill) ||
        lowerText.includes(skill.replace(/\./g, '').replace(/-/g, ' '))
    );
};

/**
 * Find section in text
 * @param {string} text - Full text
 * @param {string[]} sectionHeaders - Headers to look for
 * @returns {Object} - Section name and content
 */
const findSections = (text, sectionHeaders) => {
    const sections = {};
    const lowerText = text.toLowerCase();

    sectionHeaders.forEach(header => {
        const index = lowerText.indexOf(header);
        if (index !== -1) {
            sections[header] = index;
        }
    });

    return sections;
};

/**
 * Split text into meaningful lines
 * @param {string} text - Text to split
 * @returns {string[]} - Array of lines
 */
const splitIntoLines = (text) => {
    return text
        .split(/[\n\r]+|(?<=\.)\s+/)
        .map(line => line.trim())
        .filter(line => line.length > 10 && line.length < 300);
};

/**
 * Derive bullet points from resume text
 * @param {string} text - Resume text content
 * @returns {string[]} - Array of bullet points for display
 */
export const deriveBulletsFromResume = (text) => {
    if (!text || text.length < 50) {
        return ['Unable to extract content from resume'];
    }

    const bullets = [];
    const skills = extractSkills(text);
    const lines = splitIntoLines(text);
    const sections = findSections(text, RESUME_SECTIONS);

    // Add detected sections
    Object.keys(sections).forEach(section => {
        bullets.push(`📋 Found section: ${section.charAt(0).toUpperCase() + section.slice(1)}`);
    });

    // Add skills summary
    if (skills.length > 0) {
        bullets.push(`🛠️ Detected skills: ${skills.slice(0, 8).join(', ')}${skills.length > 8 ? ` +${skills.length - 8} more` : ''}`);
    }

    // Add experience/achievement lines (lines with action verbs or metrics)
    const actionVerbs = ['led', 'built', 'developed', 'created', 'designed', 'implemented', 'managed', 'improved', 'reduced', 'increased', 'launched', 'delivered'];
    const experienceLines = lines.filter(line => {
        const lowerLine = line.toLowerCase();
        return actionVerbs.some(verb => lowerLine.startsWith(verb) || lowerLine.includes(` ${verb} `)) ||
            /\d+%|\$[\d,]+|\d+\s*(users|customers|projects|team)/i.test(line);
    }).slice(0, 4);

    experienceLines.forEach(line => {
        bullets.push(`💼 ${line.substring(0, 100)}${line.length > 100 ? '...' : ''}`);
    });

    // Add education indicator
    if (text.toLowerCase().includes('bachelor') || text.toLowerCase().includes('master') || text.toLowerCase().includes('degree')) {
        const eduMatch = text.match(/(?:bachelor|master|phd|b\.s\.|m\.s\.|b\.a\.|m\.a\.)[^.]+/i);
        if (eduMatch) {
            bullets.push(`🎓 ${eduMatch[0].substring(0, 80)}`);
        }
    }

    // Ensure minimum bullets
    if (bullets.length < 3) {
        bullets.push(`📄 Resume contains ${text.split(/\s+/).length} words`);
        bullets.push(`📝 ${lines.length} content sections identified`);
    }

    return bullets.slice(0, 8);
};

/**
 * Derive bullet points from job description text
 * @param {string} text - Job description text
 * @returns {string[]} - Array of bullet points for display
 */
export const deriveBulletsFromJob = (text) => {
    if (!text || text.length < 50) {
        return ['Unable to extract content from job description'];
    }

    const bullets = [];
    const skills = extractSkills(text);
    const lines = splitIntoLines(text);
    const sections = findSections(text, JOB_SECTIONS);

    // Add detected sections
    const sectionKeys = Object.keys(sections);
    if (sectionKeys.length > 0) {
        bullets.push(`📋 Found ${sectionKeys.length} sections: ${sectionKeys.slice(0, 3).join(', ')}`);
    }

    // Add required skills
    if (skills.length > 0) {
        bullets.push(`🎯 Required skills: ${skills.slice(0, 8).join(', ')}${skills.length > 8 ? ` +${skills.length - 8} more` : ''}`);
    }

    // Find responsibility/requirement lines
    const requirementLines = lines.filter(line => {
        const lowerLine = line.toLowerCase();
        return lowerLine.includes('experience') ||
            lowerLine.includes('years') ||
            lowerLine.includes('proficiency') ||
            lowerLine.includes('knowledge') ||
            lowerLine.includes('ability to') ||
            lowerLine.includes('must have') ||
            /\d+\+?\s*years?/i.test(line);
    }).slice(0, 4);

    requirementLines.forEach(line => {
        bullets.push(`📌 ${line.substring(0, 100)}${line.length > 100 ? '...' : ''}`);
    });

    // Add experience level indicator
    const yearsMatch = text.match(/(\d+)\+?\s*(?:years?|yrs?)/i);
    if (yearsMatch) {
        bullets.push(`⏱️ Experience required: ${yearsMatch[1]}+ years`);
    }

    // Ensure minimum bullets
    if (bullets.length < 3) {
        bullets.push(`📄 Job posting contains ${text.split(/\s+/).length} words`);
    }

    return bullets.slice(0, 8);
};

export default {
    deriveBulletsFromResume,
    deriveBulletsFromJob,
    extractSkills,
};
