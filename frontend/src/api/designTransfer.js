/**
 * Design Transfer API client
 */
import client, { API_BASE_URL } from './client';

const BASE = '/design-transfer';

/**
 * Start a design transfer job by uploading source resume + target design
 */
export const startDesignTransfer = async (sourceFile, designFile) => {
    const formData = new FormData();
    formData.append('source', sourceFile);
    formData.append('design', designFile);

    const response = await client.post(`${BASE}/start`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 120000, // 2 min for upload
    });
    return response.data;
};

/**
 * Poll processing status
 */
export const getDesignTransferStatus = async (jobId) => {
    const response = await client.get(`${BASE}/status/${jobId}`);
    return response.data;
};

/**
 * Get current resume JSON
 */
export const getResumeJson = async (jobId) => {
    const response = await client.get(`${BASE}/resume-json/${jobId}`);
    return response.data;
};

/**
 * Update resume JSON (from editor)
 */
export const updateResumeJson = async (jobId, resumeJson) => {
    const response = await client.put(`${BASE}/resume-json/${jobId}`, {
        resume_json: resumeJson,
    });
    return response.data;
};

/**
 * Get preview URL (returns the full URL for iframe src)
 */
export const getPreviewUrl = (jobId) => {
    return `${API_BASE_URL}${BASE}/preview/${jobId}`;
};

/**
 * Export PDF — returns blob
 */
export const exportPdf = async (jobId, format = 'design') => {
    const response = await client.post(
        `${BASE}/export/${jobId}`,
        { format },
        { responseType: 'blob', timeout: 120000 }
    );
    return response.data;
};

/**
 * Reset resume to original
 */
export const resetResume = async (jobId) => {
    const response = await client.post(`${BASE}/reset/${jobId}`);
    return response.data;
};

/**
 * Download helper — triggers browser file download from blob
 */
export const downloadBlob = (blob, filename) => {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
};
