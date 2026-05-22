import client from './client';

export const listStories = async () => {
    const response = await client.get('/api/interview-prep/stories');
    return response.data;
};

export const getStory = async (id) => {
    const response = await client.get(`/api/interview-prep/stories/${id}`);
    return response.data;
};

export const createStory = async (data) => {
    const response = await client.post('/api/interview-prep/stories', data);
    return response.data;
};

export const updateStory = async (id, data) => {
    const response = await client.put(`/api/interview-prep/stories/${id}`, data);
    return response.data;
};

export const deleteStory = async (id) => {
    const response = await client.delete(`/api/interview-prep/stories/${id}`);
    return response.data;
};

export const getCompanyIntel = async (company) => {
    const response = await client.post(`/api/interview-prep/company/${encodeURIComponent(company)}`);
    return response.data;
};

export const prepareInterview = async (data) => {
    const response = await client.post('/api/interview-prep/prepare', data);
    return response.data;
};

export const generateStarR = async (data) => {
    const response = await client.post('/api/interview-prep/generate-starr', data);
    return response.data;
};

export default {
    listStories,
    getStory,
    createStory,
    updateStory,
    deleteStory,
    getCompanyIntel,
    prepareInterview,
    generateStarR,
};
