import client from '../api/client';
import { useAppStore } from '../store/useAppStore';

const USER_STORAGE_KEYS = ['authToken', 'userEmail', 'userName', 'userPicture'];

export const applyAuthPayload = (payload = {}) => {
    const state = useAppStore.getState();

    if (payload.email) {
        localStorage.setItem('userEmail', payload.email);
    }
    if (payload.name) {
        localStorage.setItem('userName', payload.name);
    }
    if (payload.picture) {
        localStorage.setItem('userPicture', payload.picture);
    }

    state.setCredits(payload.credits ?? 0);
    state.setAuthState(payload);
};

export const clearStoredAuth = () => {
    USER_STORAGE_KEYS.forEach((key) => localStorage.removeItem(key));
    const state = useAppStore.getState();
    state.clearAuthState();
    state.setCredits(0);
};

export const refreshAuthState = async () => {
    const token = localStorage.getItem('authToken');
    if (!token) {
        clearStoredAuth();
        return null;
    }

    try {
        const response = await client.get('/api/auth/me');
        applyAuthPayload(response.data);
        return response.data;
    } catch (error) {
        const status = error?.status || error?.originalError?.response?.status;
        if (status === 401) {
            clearStoredAuth();
        }
        throw error;
    }
};
