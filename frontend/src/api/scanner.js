import client from './client';

export const listCompanies = async () => {
    const response = await client.get('/api/scanner/companies');
    return response.data;
};

export const listWatchedCompanies = async () => {
    const response = await client.get('/api/scanner/companies');
    const all = response.data;
    return Array.isArray(all) ? all.filter((c) => c.is_watched) : [];
};

export const watchCompany = async (companyId) => {
    const response = await client.post(`/api/scanner/companies/${companyId}/watch`);
    return response.data;
};

export const unwatchCompany = async (companyId) => {
    const response = await client.delete(`/api/scanner/companies/${companyId}/watch`);
    return response.data;
};

export const triggerScan = async () => {
    const response = await client.post('/api/scanner/scan');
    return response.data;
};

export const getScanHistory = async () => {
    const response = await client.get('/api/scanner/history');
    return response.data;
};

export const seedDefaultCompanies = async () => {
    const response = await client.post('/api/scanner/seed');
    return response.data;
};

export default {
    listCompanies,
    listWatchedCompanies,
    watchCompany,
    unwatchCompany,
    triggerScan,
    getScanHistory,
    seedDefaultCompanies,
};
