/**
 * Jobs API Client
 * Provides functions to interact with the jobs API endpoints
 */

import client, { API_BASE_URL, reportCreditCharge } from './client';

const STREAM_TIMEOUT_MS = 300000;

const parseSseEvent = (rawEvent) => {
    const payload = rawEvent
        .split('\n')
        .filter(line => line.startsWith('data:'))
        .map(line => line.slice(5).trimStart())
        .join('\n')
        .trim();

    if (!payload) {
        return null;
    }

    return JSON.parse(payload);
};

/**
 * Find matching jobs based on resume
 * @param {File} resumeFile - The resume file to upload
 * @param {string} country - The country to filter jobs for (default: 'US')
 * @param {string} city - The city to filter jobs for (optional)
 * @param {string} jobType - Job type filter (fulltime/parttime/contract/internship or 'all')
 * @param {string} workMode - Work mode filter (remote/hybrid/onsite or 'all')
 * @param {Object} preferences - User job preferences
 * @returns {Promise<FindJobsResponse>}
 */
export const findMatchingJobs = async (resumeFile, country = 'US', city = '', jobType = 'all', workMode = 'all', preferences = {}, useCoreSkills = false) => {
    try {
        const formData = new FormData();
        formData.append('resume', resumeFile);
        formData.append('country', country);
        if (city) {
            formData.append('city', city);
        }

        if (jobType && jobType !== 'all') {
            formData.append('job_type', jobType);
        }

        if (workMode && workMode !== 'all') {
            formData.append('work_mode', workMode);
        }


        // User-specified job preferences
        if (preferences.targetRole) {
            formData.append('target_role', preferences.targetRole);
        }
        if (preferences.targetIndustry) {
            formData.append('target_industry', preferences.targetIndustry);
        }
        if (preferences.targetExperience) {
            formData.append('target_experience', preferences.targetExperience);
        }
        


        const authToken = localStorage.getItem('authToken');
        const headers = {
            'Content-Type': 'multipart/form-data',
        };

        if (authToken) {
            headers['Authorization'] = `Bearer ${authToken}`;
        }

        const response = await client.post('/jobs/find-matching', formData, {
            headers,
            timeout: 180000,
        });
        return response.data;
    } catch (error) {
        console.error('Failed to find matching jobs:', error);
        throw error;
    }
};

/**
 * Find matching jobs with Server-Sent Events (SSE) streaming.
 * Jobs are delivered progressively as they're found and scored.
 *
 * @param {File} resumeFile - The resume file to upload
 * @param {Object} options - Search options
 * @param {string} options.country - Country filter (default: 'US')
 * @param {string} options.city - City filter (optional)
 * @param {string} options.jobType - Job type filter
 * @param {string} options.workMode - Work mode filter
 * @param {Object} options.preferences - User job preferences
 * @param {Object} callbacks - Event callbacks
 * @param {Function} callbacks.onProfile - Called when profile analysis is ready
 * @param {Function} callbacks.onJob - Called for each job found
 * @param {Function} callbacks.onComplete - Called when all jobs are found
 * @param {Function} callbacks.onError - Called on error
 * @returns {Promise<void>}
 */
export const findMatchingJobsStream = async (
    resumeFile,
    { country = 'US', city = '', jobType = 'all', workMode = 'all', preferences = {}, useCoreSkills = false } = {},
    { onProfile, onJob, onComplete, onError } = {}
) => {
    const formData = new FormData();
    formData.append('resume', resumeFile);
    formData.append('country', country);

    if (city) {
        formData.append('city', city);
    }
    if (jobType && jobType !== 'all') {
        formData.append('job_type', jobType);
    }
    if (workMode && workMode !== 'all') {
        formData.append('work_mode', workMode);
    }
    if (preferences.targetRole) {
        formData.append('target_role', preferences.targetRole);
    }
    if (preferences.targetIndustry) {
        formData.append('target_industry', preferences.targetIndustry);
    }
    if (preferences.targetExperience) {
        formData.append('target_experience', preferences.targetExperience);
    }
    


    const authToken = localStorage.getItem('authToken');
    const headers = {};
    if (authToken) {
        headers['Authorization'] = `Bearer ${authToken}`;
    }

    const controller = new AbortController();
    let timeoutId = null;
    let completeCalled = false;
    let jobCount = 0;

    const resetTimeout = () => {
        window.clearTimeout(timeoutId);
        timeoutId = window.setTimeout(() => {
            controller.abort();
        }, STREAM_TIMEOUT_MS);
    };

    const handleEvent = (eventData) => {
        if (!eventData?.type) {
            return;
        }

        switch (eventData.type) {
            case 'profile':
                onProfile?.(eventData.data);
                break;
            case 'job':
                jobCount += 1;
                onJob?.(eventData.data);
                break;
            case 'complete':
                completeCalled = true;
                onComplete?.(eventData.total ?? jobCount, eventData.search_summary);
                break;
            case 'error':
                throw new Error(eventData.message || 'Streaming job search failed.');
            default:
                break;
        }
    };

    try {
        resetTimeout();

        const response = await fetch(`${API_BASE_URL}/jobs/find-matching-stream`, {
            method: 'POST',
            body: formData,
            headers,
            signal: controller.signal,
        });

        if (!response.ok) {
            const errorText = await response.text();
            throw new Error(errorText || `HTTP ${response.status}`);
        }

        reportCreditCharge(response.headers.get('x-credits-charged'));

        if (!response.body) {
            throw new Error('Streaming response body is unavailable.');
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();

            if (done) {
                break;
            }

            resetTimeout();
            buffer += decoder.decode(value, { stream: true });

            const rawEvents = buffer.split('\n\n');
            buffer = rawEvents.pop() || '';

            for (const rawEvent of rawEvents) {
                const trimmedEvent = rawEvent.trim();
                if (!trimmedEvent || trimmedEvent.startsWith(':')) {
                    continue;
                }

                let eventData = null;
                try {
                    eventData = parseSseEvent(trimmedEvent);
                } catch (parseError) {
                    console.warn('Failed to parse SSE event:', trimmedEvent, parseError);
                    continue;
                }

                if (eventData) {
                    handleEvent(eventData);
                }
            }
        }

        const trailingEvent = buffer.trim();
        if (trailingEvent) {
            let eventData = null;
            try {
                eventData = parseSseEvent(trailingEvent);
            } catch (parseError) {
                console.warn('Failed to parse trailing SSE event:', trailingEvent, parseError);
            }

            if (eventData) {
                handleEvent(eventData);
            }
        }

        if (!completeCalled) {
            onComplete?.(
                jobCount,
                jobCount > 0
                    ? `Found ${jobCount} job listing${jobCount === 1 ? '' : 's'}.`
                    : 'Search completed.'
            );
        }
    } catch (error) {
        const handledError = error?.name === 'AbortError'
            ? new Error('Job search timed out after 60 seconds. Please try again.')
            : error;

        console.error('Streaming job search failed:', handledError);
        onError?.(handledError);
        throw handledError;
    } finally {
        window.clearTimeout(timeoutId);
    }
};

/**
 * Apply to a job with resume
 * @param {File} resumeFile - The resume file to use for application
 * @param {string} jobId - The ID of the job to apply to
 * @param {string} jobUrl - Optional URL for the job posting
 * @returns {Promise<ApplyResponse>}
 */
export const applyToJob = async (resumeFile, jobId, jobUrl = null) => {
    try {
        const formData = new FormData();
        formData.append('resume', resumeFile);
        formData.append('jobId', jobId);
        if (jobUrl) {
            formData.append('jobUrl', jobUrl);
        }

        const response = await client.post('/jobs/apply', formData, {
            headers: {
                'Content-Type': 'multipart/form-data',
            },
        });
        return response.data;
    } catch (error) {
        console.error('Failed to apply to job:', error);
        throw error;
    }
};

/**
 * Get list of supported job sources
 * @returns {Promise<{sources: Array}>}
 */
export const getJobSources = async () => {
    try {
        const response = await client.get('/jobs/sources');
        return response.data;
    } catch (error) {
        console.error('Failed to get job sources:', error);
        throw error;
    }
};
