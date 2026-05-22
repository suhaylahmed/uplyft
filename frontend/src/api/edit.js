/**
 * Edit Resume API client functions
 */

import client from './client';

/**
 * Get available standard templates
 */
export const getTemplates = async () => {
    const response = await client.get('/edit/templates');
    return response.data;
};

/**
 * Parse resume into structured sections
 */
export const parseResume = async (file) => {
    const formData = new FormData();
    formData.append('resume_file', file);

    const response = await client.post('/edit/parse', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
    });
    return response.data;
};

/**
 * Convert resume to a standard template
 */
export const convertToTemplate = async (file, templateId, saveToAccount = false, resumeName = null) => {
    const formData = new FormData();
    formData.append('resume_file', file);
    formData.append('template_id', templateId);
    formData.append('save_to_account', saveToAccount);
    if (resumeName) {
        formData.append('resume_name', resumeName);
    }

    const response = await client.post('/edit/convert', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
    });
    return response.data;
};

/**
 * Mimic a custom template layout
 */
export const mimicTemplate = async (resumeFile, templateFile, saveToAccount = false, resumeName = null) => {
    const formData = new FormData();
    formData.append('resume_file', resumeFile);
    formData.append('template_file', templateFile);
    formData.append('save_to_account', saveToAccount);
    if (resumeName) {
        formData.append('resume_name', resumeName);
    }

    const response = await client.post('/edit/mimic', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
    });
    return response.data;
};

/**
 * Export resume to specified format
 */
export const exportResume = async (content, format, templateId = null) => {
    const formData = new FormData();
    formData.append('content', content);
    formData.append('format', format);
    if (templateId) {
        formData.append('template_id', templateId);
    }

    const response = await client.post('/edit/export', formData, {
        responseType: 'blob',
        headers: { 'Content-Type': 'multipart/form-data' }
    });

    return response.data;
};

/**
 * Get user's saved resumes
 */
export const getUserResumes = async () => {
    const response = await client.get('/edit/resumes');
    return response.data;
};

/**
 * Download a saved resume
 */
export const downloadSavedResume = async (resumeId, format = 'pdf') => {
    const response = await client.get(`/edit/resumes/${resumeId}/download?format=${format}`, {
        responseType: 'blob'
    });
    return response.data;
};

/**
 * Delete a saved resume
 */
export const deleteSavedResume = async (resumeId) => {
    const response = await client.delete(`/edit/resumes/${resumeId}`);
    return response.data;
};

/**
 * Trigger file download from blob
 */
export const downloadBlob = (blob, filename) => {
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
};
