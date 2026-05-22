import client from './client';

export const listPipelineItems = async () => {
    const response = await client.get('/api/pipeline/');
    return response.data;
};

export const addPipelineItem = async (formData) => {
    const response = await client.post('/api/pipeline/', formData);
    return response.data;
};

export const addBulkPipelineItems = async (items) => {
    const response = await client.post('/api/pipeline/bulk', { items });
    return response.data;
};

export const updatePipelineItem = async (id, data) => {
    const response = await client.patch(`/api/pipeline/${id}`, data);
    return response.data;
};

export const evaluatePipelineItem = async (id, resumeFile = null) => {
    const formData = new FormData();
    if (resumeFile) {
        formData.append('resume_file', resumeFile);
    }
    const response = await client.post(`/api/pipeline/${id}/evaluate`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
};

export default {
    listPipelineItems,
    addPipelineItem,
    addBulkPipelineItems,
    updatePipelineItem,
    evaluatePipelineItem,
};
