import client from './client';

export const listFollowUps = async () => {
    const response = await client.get('/api/follow-ups/');
    return response.data;
};

export const completeFollowUp = async (id) => {
    const response = await client.post(`/api/follow-ups/${id}/complete`);
    return response.data;
};

export const dismissFollowUp = async (id) => {
    const response = await client.post(`/api/follow-ups/${id}/dismiss`);
    return response.data;
};

export default { listFollowUps, completeFollowUp, dismissFollowUp };
