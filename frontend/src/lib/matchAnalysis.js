/**
 * Client-side match analysis
 * Performs skill matching between resume and job description
 */

import { extractSkills } from './deriveBulletsFromText';


/**
 * Perform match analysis between resume and job description
 * @param {string} resumeText - Resume text content
 * @param {string} jobText - Job description text
 * @returns {Object} - Analysis results
 */
export const performMatchAnalysis = (resumeText, jobText) => {
    const resumeSkills = extractSkills(resumeText);
    const jobSkills = extractSkills(jobText);

    // Find matched skills (in both resume and job)
    const matchedSkills = resumeSkills.filter(skill =>
        jobSkills.some(js => js.toLowerCase() === skill.toLowerCase())
    );

    // Find missing skills (in job but not in resume)
    const missingSkills = jobSkills.filter(skill =>
        !resumeSkills.some(rs => rs.toLowerCase() === skill.toLowerCase())
    );

    // Calculate match score
    const totalRequired = jobSkills.length || 1;
    const matchScore = Math.round((matchedSkills.length / totalRequired) * 100);

    // Generate interview questions based on job skills
    const interviewQuestions = generateInterviewQuestions(jobSkills, matchedSkills, missingSkills);

    // Get skills to learn with resources
    const skillsToLearn = [];

    // Add any missing skills not covered by mock
    missingSkills.forEach(skill => {
        if (!skillsToLearn.some(s => s.name.toLowerCase() === skill.toLowerCase())) {
            skillsToLearn.push({
                name: skill.charAt(0).toUpperCase() + skill.slice(1),
                priority: 'Medium',
                resources: [
                    { name: `Learn ${skill}`, url: `https://www.google.com/search?q=learn+${encodeURIComponent(skill)}`, type: 'search' }
                ]
            });
        }
    });

    return {
        matchScore: Math.min(100, Math.max(0, matchScore + 15)), // Slight boost to make scores more realistic
        matchedSkills: matchedSkills.map(s => s.charAt(0).toUpperCase() + s.slice(1)),
        missingSkills: missingSkills.map(s => s.charAt(0).toUpperCase() + s.slice(1)),
        skillsToLearn: skillsToLearn.slice(0, 5),
        interviewQuestions,
    };
};

/**
 * Generate relevant interview questions
 * @param {string[]} jobSkills - Skills from job description
 * @param {string[]} matchedSkills - Skills user has
 * @param {string[]} missingSkills - Skills user lacks
 * @returns {Array} - Interview questions
 */
const generateInterviewQuestions = (jobSkills, matchedSkills, missingSkills) => {
    const questions = [];

    // Questions about matched skills (user should be prepared for these)
    matchedSkills.slice(0, 3).forEach(skill => {
        questions.push({
            question: `Describe your experience with ${skill} and a challenging problem you solved using it.`,
            category: 'Technical',
            skill: skill.charAt(0).toUpperCase() + skill.slice(1),
        });
    });

    // Questions about missing skills (user might be asked about willingness to learn)
    missingSkills.slice(0, 2).forEach(skill => {
        questions.push({
            question: `How would you approach learning ${skill} to contribute to projects using it?`,
            category: 'Growth',
            skill: skill.charAt(0).toUpperCase() + skill.slice(1),
        });
    });

    // Standard behavioral questions
    questions.push({
        question: 'Tell me about a time you disagreed with a teammate on a technical decision.',
        category: 'Behavioral',
        skill: 'Collaboration',
    });

    questions.push({
        question: 'How do you prioritize tasks when working on multiple projects?',
        category: 'Behavioral',
        skill: 'Time Management',
    });

    return questions.slice(0, 8);
};

export default {
    performMatchAnalysis,
};
