import client from './client';

export const getAnalysis = async () => {
    const response = await client.get('/api/patterns/analysis');
    return response.data;
};

export const getRecommendations = async () => {
    const response = await client.get('/api/patterns/recommendations');
    return response.data;
};

export default { getAnalysis, getRecommendations };
