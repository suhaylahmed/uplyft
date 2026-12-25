/**
 * Dashboard API Client
 * Provides functions to interact with the dashboard API endpoints
 */

import client from './client';

/**
 * Get complete dashboard summary
 * @returns {Promise<DashboardSummary>}
 */
export const getDashboardSummary = async () => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get('/dashboard/summary', {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to get dashboard summary:', error);
        throw error;
    }
};

/**
 * Get the user's activity streak
 * @returns {Promise<{days: number, isActive: boolean, longestStreak: number}>}
 */
export const getStreak = async () => {
    const response = await client.get('/dashboard/streak');
    return response.data;
};

/**
 * Get performance scorecard data
 * @returns {Promise<ScorecardData>}
 */
export const getScorecard = async () => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get('/dashboard/scorecard', {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to get scorecard:', error);
        throw error;
    }
};

/**
 * Get prioritized actions
 * @returns {Promise<{actions: ActionItem[]}>}
 */
export const getActions = async () => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get('/dashboard/actions', {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to get actions:', error);
        throw error;
    }
};

/**
 * Get resume health checklist
 * @returns {Promise<{checklist: ChecklistItem[]}>}
 */
export const getChecklist = async () => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get('/dashboard/checklist', {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to get checklist:', error);
        throw error;
    }
};

/**
 * Update checklist item completion status
 * @param {number} itemIndex - Index of the checklist item
 * @param {boolean} completed - New completion status
 * @returns {Promise<{success: boolean}>}
 */
export const updateChecklistItem = async (itemIndex, completed) => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.post(`/dashboard/checklist/${itemIndex}?completed=${completed}`, {}, {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to update checklist item:', error);
        throw error;
    }
};

/**
 * Get resume version history
 * @returns {Promise<{versions: ResumeVersion[]}>}
 */
export const getResumeVersions = async () => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get('/dashboard/versions', {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to get resume versions:', error);
        throw error;
    }
};

/**
 * Compare two resume versions
 * @param {string} version1Id - First version ID
 * @param {string} version2Id - Second version ID
 * @returns {Promise<VersionComparison>}
 */
export const compareVersions = async (version1Id, version2Id) => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.post('/dashboard/versions/compare', null, {
            params: { version1_id: version1Id, version2_id: version2Id },
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to compare versions:', error);
        throw error;
    }
};

/**
 * Get job application funnel data
 * @returns {Promise<FunnelData>}
 */
export const getApplicationFunnel = async () => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get('/dashboard/funnel', {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to get application funnel:', error);
        throw error;
    }
};

/**
 * Update funnel stage count
 * @param {string} stageName - Name of the stage
 * @param {number} count - New count
 * @returns {Promise<{success: boolean}>}
 */
export const updateFunnelStage = async (stageName, count) => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.post(`/dashboard/funnel/stage/${stageName}?count=${count}`, {}, {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to update funnel stage:', error);
        throw error;
    }
};

/**
 * Get AI insights and coaching tips
 * @returns {Promise<{insights: AIInsight[], quickQuestions: string[]}>}
 */
export const getAIInsights = async () => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get('/dashboard/insights', {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to get AI insights:', error);
        throw error;
    }
};

/**
 * Ask the AI coach a question
 * @param {string} question - Question to ask
 * @returns {Promise<{question: string, answer: string}>}
 */
export const askAICoach = async (question) => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.post('/dashboard/insights/ask', null, {
            params: { question },
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to ask AI coach:', error);
        throw error;
    }
};

/**
 * Get skill gap analysis
 * @returns {Promise<{skills: SkillDimension[], biggestGap: {dimension: string, gap: number}}>}
 */
export const getSkillsRadar = async () => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get('/dashboard/skills-radar', {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to get skills radar:', error);
        throw error;
    }
};

/**
 * Get recent activity feed
 * @returns {Promise<{activities: ActivityItem[], streak: StreakData, weeklyGoal: WeeklyGoal}>}
 */
export const getRecentActivity = async () => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get('/dashboard/activity', {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to get recent activity:', error);
        throw error;
    }
};

/**
 * Track a new user activity
 * @param {string} activityType - Type of activity
 * @param {string} title - Activity title/description
 * @returns {Promise<{success: boolean, activity: ActivityItem}>}
 */
export const trackActivity = async (activityType, title) => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.post('/dashboard/activity/track', null, {
            params: { activity_type: activityType, title },
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to track activity:', error);
        throw error;
    }
};

/**
 * Get user's suitable jobs from their latest job search
 * @returns {Promise<{jobs: Job[]}>}
 */
export const getSuitableJobs = async (limit = 5) => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get('/dashboard/suitable-jobs', {
            params: { limit },
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to get suitable jobs:', error);
        throw error;
    }
};

/**
 * Get user's generated documents (resumes and cover letters)
 * @returns {Promise<{documents: Document[]}>}
 */
export const getUserDocuments = async () => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get('/dashboard/user-documents', {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to get user documents:', error);
        throw error;
    }
};

/**
 * Get user's latest stored resume rating from the database
 * @returns {Promise<{latest_rating: object|null, rating_history: Array}>}
 */
export const getResumeRating = async () => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get('/dashboard/resume-rating', {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to get resume rating:', error);
        throw error;
    }
};

/**
 * Save user's latest resume rating to the database
 * @param {Object} ratingData - Rating data to persist
 * @returns {Promise<{success: boolean}>}
 */
export const saveResumeRating = async (ratingData) => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.post('/dashboard/resume-rating', ratingData, {
            headers: {
                'Authorization': `Bearer ${authToken}`,
                'Content-Type': 'application/json',
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to save resume rating:', error);
        throw error;
    }
};

/**
 * Get a signed download URL for a generated resume document
 * @param {string} docId - The document ID
 * @returns {Promise<{download_url: string}>}
 */
export const getDocumentDownloadUrl = async (docId) => {
    try {
        const authToken = localStorage.getItem('authToken');
        const response = await client.get(`/dashboard/user-documents/${docId}/download`, {
            headers: {
                'Authorization': `Bearer ${authToken}`,
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to get download URL:', error);
        throw error;
    }
};

export default {
    getDashboardSummary,
    getStreak,
    getScorecard,
    getActions,
    getChecklist,
    updateChecklistItem,
    getResumeVersions,
    compareVersions,
    getApplicationFunnel,
    updateFunnelStage,
    getAIInsights,
    askAICoach,
    getSkillsRadar,
    getRecentActivity,
    trackActivity,
    getSuitableJobs,
    getUserDocuments,
    getResumeRating,
    saveResumeRating,
    getDocumentDownloadUrl,
};