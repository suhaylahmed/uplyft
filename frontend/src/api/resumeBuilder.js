/**
 * Resume Builder API client
 * Handles PDF export and resume CRUD
 */
import client, { API_BASE_URL, fetchWithRetry, reportCreditCharge } from './client';

/**
 * Default empty resume schema
 */
export const DEFAULT_RESUME = {
    contact: { name: '', email: '', phone: '', website: '', location: '', linkedin: '' },
    summary: '',
    experience: [],
    education: [],
    projects: [],
    skills: [],
    certifications: [],
};

/**
 * Generate PDF from resume data.
 * Returns a Blob if the backend returns PDF bytes,
 * or a JSON object with { html, message } as fallback.
 */
export const renderPdf = async (resume, templateId) => {
    const authToken = localStorage.getItem('authToken');

    const response = await fetchWithRetry(`${API_BASE_URL}/resume-builder/render/pdf`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
        },
        body: JSON.stringify({
            resume,
            template_id: templateId,
        }),
    });

    if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `PDF generation failed (${response.status})`);
    }

    reportCreditCharge(response.headers.get('x-credits-charged'));

    const contentType = response.headers.get('content-type') || '';

    if (contentType.includes('application/pdf')) {
        // Backend returned PDF bytes — return as Blob
        const blob = await response.blob();
        return { blob, filename: `resume_${templateId}.pdf` };
    } else {
        // Backend returned JSON fallback (HTML for browser print)
        const data = await response.json();
        return { html: data.html, message: data.message };
    }
};

/**
 * Get saved resume for the current user
 */
export const getSavedResume = async () => {
    const response = await client.get('/resume-builder/resume');
    return response.data;
};

/**
 * Save/update resume (autosave)
 */
export const saveResume = async (resumeJson, selectedTemplateId) => {
    const response = await client.put('/resume-builder/resume', {
        resume_json: resumeJson,
        selected_template_id: selectedTemplateId,
    });
    return response.data;
};

/**
 * Parse uploaded resume file and auto-fill the builder.
 * Accepts a File object and returns the parsed resume data.
 * @deprecated Use parseResumeText() with client-side extraction instead.
 */
export const parseResumeUpload = async (file) => {
    const authToken = localStorage.getItem('authToken');

    const formData = new FormData();
    formData.append('file', file);

    const response = await fetchWithRetry(`${API_BASE_URL}/resume-builder/parse-upload`, {
        method: 'POST',
        headers: {
            ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
        },
        body: formData,
    });

    if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `Failed to parse resume (${response.status})`);
    }

    // Parse JSON response (fetch doesn't have .data like axios)
    const data = await response.json();
    return data;
};

/**
 * Parse resume from pre-extracted raw text (hybrid pipeline).
 * Text is extracted in the browser; this sends only the text to the backend
 * for deterministic schema conversion + confidence scoring.
 *
 * @param {{ raw_text: string, source: "pdf"|"docx", meta?: object }} payload
 * @param {{ saveDraft?: boolean }} options - The backend saves the result over the signed-in
 *   user's Resume Builder draft. Pass saveDraft: false to parse without an account and keep that draft.
 * @returns {Promise<{ resume: object, confidence: number, warnings: string[] }>}
 */
export const parseResumeText = async ({ raw_text, source, meta }, { saveDraft = true } = {}) => {
    const authToken = saveDraft ? localStorage.getItem('authToken') : null;

    const response = await fetchWithRetry(`${API_BASE_URL}/resume-builder/parse-text`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
        },
        body: JSON.stringify({ raw_text, source, meta }),
    });

    if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `Failed to parse resume text (${response.status})`);
    }

    const data = await response.json();
    return data;
};
