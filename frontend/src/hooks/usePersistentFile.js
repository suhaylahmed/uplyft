import { useState, useEffect, useCallback, useRef } from 'react';

/**
 * Session key prefix for all persistent storage keys.
 * This helps identify and clear all session data when needed.
 */
const SESSION_KEY_PREFIX = 'resumaxxing_';

/**
 * Key used to track if this is a new page session (after reload)
 */
const SESSION_INITIALIZED_KEY = `${SESSION_KEY_PREFIX}_session_initialized`;

/**
 * Get the full session storage key with prefix.
 * @param {string} key - The base key
 * @returns {string} - The prefixed key
 */
const getSessionKey = (key) => `${SESSION_KEY_PREFIX}${key}`;

/**
 * Check if this is a new page session (after reload).
 * Uses a sessionStorage flag that gets cleared on page reload.
 *
 * IMPORTANT: The result is cached so that ALL hooks that call this
 * function in the same page load get the same answer. Without caching,
 * only the first hook (usePersistentFile) would see `true` and clear its
 * data, while subsequent hooks (usePersistentText) would see `false` and
 * restore stale data — creating an inconsistent state.
 *
 * @returns {boolean} - true if this is a new session (page was reloaded)
 */
let _cachedIsNewSession = null;
const isNewSession = () => {
    if (_cachedIsNewSession !== null) return _cachedIsNewSession;
    const sessionFlag = sessionStorage.getItem(SESSION_INITIALIZED_KEY);
    if (!sessionFlag) {
        // First time in this session, set the flag
        sessionStorage.setItem(SESSION_INITIALIZED_KEY, 'true');
        _cachedIsNewSession = true;
    } else {
        _cachedIsNewSession = false;
    }
    return _cachedIsNewSession;
};

/**
 * Custom hook for persisting file data across navigation using sessionStorage.
 * Since File objects cannot be stored directly, we store the file as base64 data.
 * Persistence is cleared when the page is reloaded or user logs out.
 * Data persists only when navigating between tabs (same page session).
 * 
 * @param {string} storageKey - The key to use for sessionStorage
 * @returns {Object} - { file, setFile, clearFile, isLoading }
 */
export const usePersistentFile = (storageKey) => {
    const [file, setFileState] = useState(null);
    const [isLoading, setIsLoading] = useState(true);
    const prefixedKey = getSessionKey(storageKey);
    const isNewSessionRef = useRef(isNewSession());

    // Load file from sessionStorage on mount
    useEffect(() => {
        const loadPersistedFile = async () => {
            try {
                // If this is a new session (page reload), clear the data
                if (isNewSessionRef.current) {
                    sessionStorage.removeItem(prefixedKey);
                    setFileState(null);
                } else {
                    // Same session (tab navigation), load persisted data
                    const persistedData = sessionStorage.getItem(prefixedKey);
                    if (persistedData) {
                        const { name, type, size, lastModified, base64Content } = JSON.parse(persistedData);

                        // Convert base64 back to Blob, then to File
                        const byteCharacters = atob(base64Content);
                        const byteNumbers = new Array(byteCharacters.length);
                        for (let i = 0; i < byteCharacters.length; i++) {
                            byteNumbers[i] = byteCharacters.charCodeAt(i);
                        }
                        const byteArray = new Uint8Array(byteNumbers);
                        const blob = new Blob([byteArray], { type });

                        // Create a new File object
                        const restoredFile = new File([blob], name, {
                            type,
                            lastModified: lastModified || Date.now()
                        });

                        setFileState(restoredFile);
                    }
                }
            } catch (error) {
                console.error('Error loading persisted file:', error);
                sessionStorage.removeItem(prefixedKey);
            } finally {
                setIsLoading(false);
            }
        };

        loadPersistedFile();
    }, [prefixedKey]);

    // Save file to sessionStorage whenever it changes
    const setFile = useCallback(async (newFile) => {
        setFileState(newFile);

        if (newFile) {
            try {
                // Convert File to base64
                const arrayBuffer = await newFile.arrayBuffer();
                const bytes = new Uint8Array(arrayBuffer);
                let binaryString = '';
                for (let i = 0; i < bytes.byteLength; i++) {
                    binaryString += String.fromCharCode(bytes[i]);
                }
                const base64Content = btoa(binaryString);

                // Store file metadata and content
                const fileData = {
                    name: newFile.name,
                    type: newFile.type,
                    size: newFile.size,
                    lastModified: newFile.lastModified,
                    base64Content
                };

                sessionStorage.setItem(prefixedKey, JSON.stringify(fileData));
            } catch (error) {
                console.error('Error persisting file:', error);
            }
        } else {
            // Clear from storage if file is null/undefined
            sessionStorage.removeItem(prefixedKey);
        }
    }, [prefixedKey]);

    // Clear the persisted file
    const clearFile = useCallback(() => {
        setFileState(null);
        sessionStorage.removeItem(prefixedKey);
    }, [prefixedKey]);

    return { file, setFile, clearFile, isLoading };
};

/**
 * Custom hook for persisting text data across navigation using sessionStorage.
 * Persistence is cleared when the page is reloaded or user logs out.
 * Data persists only when navigating between tabs (same page session).
 * 
 * @param {string} storageKey - The key to use for sessionStorage
 * @param {string} defaultValue - Default value if nothing is stored
 * @returns {Object} - { value, setValue, clearValue }
 */
export const usePersistentText = (storageKey, defaultValue = '') => {
    const [value, setValueState] = useState(defaultValue);
    const [isLoading, setIsLoading] = useState(true);
    const prefixedKey = getSessionKey(storageKey);
    const isNewSessionRef = useRef(isNewSession());

    // Load from sessionStorage on mount
    useEffect(() => {
        // If this is a new session (page reload), clear the data
        if (isNewSessionRef.current) {
            sessionStorage.removeItem(prefixedKey);
            setValueState(defaultValue);
        } else {
            // Same session (tab navigation), load persisted data
            const persistedValue = sessionStorage.getItem(prefixedKey);
            if (persistedValue !== null) {
                setValueState(persistedValue);
            }
        }
        setIsLoading(false);
    }, [prefixedKey, defaultValue]);

    // Save to sessionStorage whenever value changes
    const setValue = useCallback((newValue) => {
        setValueState(newValue);
        if (newValue !== null && newValue !== undefined) {
            sessionStorage.setItem(prefixedKey, newValue);
        } else {
            sessionStorage.removeItem(prefixedKey);
        }
    }, [prefixedKey]);

    // Clear the persisted value
    const clearValue = useCallback(() => {
        setValueState(defaultValue);
        sessionStorage.removeItem(prefixedKey);
    }, [prefixedKey, defaultValue]);

    return { value, setValue, clearValue, isLoading };
};

/**
 * Clear all session storage keys with the resumaxxing prefix.
 * This should be called on logout or when clearing all persistent data.
 */
export const clearAllSessionStorage = () => {
    const keysToRemove = [];
    for (let i = 0; i < sessionStorage.length; i++) {
        const key = sessionStorage.key(i);
        if (key && key.startsWith(SESSION_KEY_PREFIX)) {
            keysToRemove.push(key);
        }
    }
    keysToRemove.forEach(key => sessionStorage.removeItem(key));
};

export default usePersistentFile;
