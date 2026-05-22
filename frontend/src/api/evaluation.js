import client from './client';

export const evaluateJob = async (formData) => {
    const response = await client.post('/api/evaluate/', formData);
    return response.data;
};

export const getEvaluation = async (id) => {
    const response = await client.get(`/api/evaluate/${id}`);
    return response.data;
};

export const listEvaluations = async () => {
    const response = await client.get('/api/evaluate/user/list');
    return response.data;
};

export default { evaluateJob, getEvaluation, listEvaluations };
