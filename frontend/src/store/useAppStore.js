import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { useMemo } from 'react';

/**
 * File storage helper - converts File to storable object
 * @param {File} file - The file to serialize
 * @returns {Promise<Object>} - Serializable file data
 */
const serializeFile = async (file) => {
    if (!file) return null;

    const arrayBuffer = await file.arrayBuffer();
    const bytes = new Uint8Array(arrayBuffer);
    let binaryString = '';
    for (let i = 0; i < bytes.byteLength; i++) {
        binaryString += String.fromCharCode(bytes[i]);
    }
    const base64Content = btoa(binaryString);

    return {
        name: file.name,
        type: file.type,
        size: file.size,
        lastModified: file.lastModified,
        base64Content
    };
};

/**
 * File restoration helper - converts stored object back to File
 * @param {Object} fileData - The serialized file data
 * @returns {File|null} - Restored File object
 */
const deserializeFile = (fileData) => {
    if (!fileData || !fileData.base64Content) return null;

    try {
        const byteCharacters = atob(fileData.base64Content);
        const byteNumbers = new Array(byteCharacters.length);
        for (let i = 0; i < byteCharacters.length; i++) {
            byteNumbers[i] = byteCharacters.charCodeAt(i);
        }
        const byteArray = new Uint8Array(byteNumbers);
        const blob = new Blob([byteArray], { type: fileData.type });

        return new File([blob], fileData.name, {
            type: fileData.type,
            lastModified: fileData.lastModified || Date.now()
        });
    } catch (error) {
        console.error('Error deserializing file:', error);
        return null;
    }
};

/**
 * Zustand store with persistence for Uplyft application
 * 
 * This store replaces the buggy usePersistentFile hook that had race conditions
 * with React StrictMode's double-mount behavior. Using localStorage persistence
 * ensures data survives navigation AND page reloads.
 * 
 * State is namespaced by page/feature to keep concerns separated.
 */
export const useAppStore = create(
    persist(
        (set, get) => ({
            // ==================== RESUME RATING STATE ====================
            resumeRating: {
                resumeFile: null,        // Stored as serialized object
                results: null,           // Parsed JSON results
                showResults: false,
                originalText: '',
                aiInsights: null         // Persisted AI Insights from /ai-insights endpoint
            },

            // Actions for resumeRating
            setResumeRatingFile: async (file) => {
                const serialized = await serializeFile(file);
                set((state) => ({
                    resumeRating: {
                        ...state.resumeRating,
                        resumeFile: serialized
                    }
                }));
            },

            clearResumeRatingFile: () => {
                set((state) => ({
                    resumeRating: {
                        ...state.resumeRating,
                        resumeFile: null
                    }
                }));
            },

            setResumeRatingResults: (results) => {
                set((state) => ({
                    resumeRating: {
                        ...state.resumeRating,
                        results
                    }
                }));
            },

            clearResumeRatingResults: () => {
                set((state) => ({
                    resumeRating: {
                        ...state.resumeRating,
                        results: null
                    }
                }));
            },

            setResumeRatingShowResults: (showResults) => {
                set((state) => ({
                    resumeRating: {
                        ...state.resumeRating,
                        showResults
                    }
                }));
            },

            setResumeRatingOriginalText: (originalText) => {
                set((state) => ({
                    resumeRating: {
                        ...state.resumeRating,
                        originalText
                    }
                }));
            },

            setResumeRatingAiInsights: (aiInsights) => {
                set((state) => ({
                    resumeRating: {
                        ...state.resumeRating,
                        aiInsights
                    }
                }));
            },

            clearResumeRatingAiInsights: () => {
                set((state) => ({
                    resumeRating: {
                        ...state.resumeRating,
                        aiInsights: null
                    }
                }));
            },

            resetResumeRating: () => {
                set((state) => ({
                    resumeRating: {
                        resumeFile: null,
                        results: null,
                        showResults: false,
                        originalText: '',
                        aiInsights: null
                    }
                }));
            },

            // ==================== TAILOR RESUME STATE ====================
            tailorResume: {
                resumeFile: null,        // Stored as serialized object
                jobText: '',             // Job description text
                results: null,           // Parsed JSON results
                showResults: false
            },

            // Actions for tailorResume
            setTailorResumeFile: async (file) => {
                const serialized = await serializeFile(file);
                set((state) => ({
                    tailorResume: {
                        ...state.tailorResume,
                        resumeFile: serialized
                    }
                }));
            },

            clearTailorResumeFile: () => {
                set((state) => ({
                    tailorResume: {
                        ...state.tailorResume,
                        resumeFile: null
                    }
                }));
            },

            setTailorResumeJobText: (jobText) => {
                set((state) => ({
                    tailorResume: {
                        ...state.tailorResume,
                        jobText
                    }
                }));
            },

            clearTailorResumeJobText: () => {
                set((state) => ({
                    tailorResume: {
                        ...state.tailorResume,
                        jobText: ''
                    }
                }));
            },

            setTailorResumeResults: (results) => {
                set((state) => ({
                    tailorResume: {
                        ...state.tailorResume,
                        results
                    }
                }));
            },

            clearTailorResumeResults: () => {
                set((state) => ({
                    tailorResume: {
                        ...state.tailorResume,
                        results: null
                    }
                }));
            },

            setTailorResumeShowResults: (showResults) => {
                set((state) => ({
                    tailorResume: {
                        ...state.tailorResume,
                        showResults
                    }
                }));
            },

            resetTailorResume: () => {
                set((state) => ({
                    tailorResume: {
                        resumeFile: null,
                        jobText: '',
                        results: null,
                        showResults: false
                    }
                }));
            },

            // ==================== ENHANCE RESUME STATE ====================
            enhanceResume: {
                resumeFile: null,        // Stored as serialized object
                results: null,           // Parsed JSON results
                showResults: false,
                originalText: '',
                missingKeywords: null,   // Missing keywords from rating analysis
                inferredRole: ''         // Inferred role from rating analysis
            },

            // Actions for enhanceResume
            setEnhanceResumeFile: async (file) => {
                const serialized = await serializeFile(file);
                set((state) => ({
                    enhanceResume: {
                        ...state.enhanceResume,
                        resumeFile: serialized
                    }
                }));
            },

            clearEnhanceResumeFile: () => {
                set((state) => ({
                    enhanceResume: {
                        ...state.enhanceResume,
                        resumeFile: null
                    }
                }));
            },

            setEnhanceResumeResults: (results) => {
                set((state) => ({
                    enhanceResume: {
                        ...state.enhanceResume,
                        results
                    }
                }));
            },

            clearEnhanceResumeResults: () => {
                set((state) => ({
                    enhanceResume: {
                        ...state.enhanceResume,
                        results: null
                    }
                }));
            },

            setEnhanceResumeShowResults: (showResults) => {
                set((state) => ({
                    enhanceResume: {
                        ...state.enhanceResume,
                        showResults
                    }
                }));
            },

            setEnhanceResumeOriginalText: (originalText) => {
                set((state) => ({
                    enhanceResume: {
                        ...state.enhanceResume,
                        originalText
                    }
                }));
            },

            setEnhanceResumeRatingContext: (missingKeywords, inferredRole) => {
                set((state) => ({
                    enhanceResume: {
                        ...state.enhanceResume,
                        missingKeywords: missingKeywords || null,
                        inferredRole: inferredRole || ''
                    }
                }));
            },

            resetEnhanceResume: () => {
                set((state) => ({
                    enhanceResume: {
                        resumeFile: null,
                        results: null,
                        showResults: false,
                        originalText: '',
                        missingKeywords: null,
                        inferredRole: ''
                    }
                }));
            },

            // ==================== JOBS FOR YOU STATE ====================
            jobsForYou: {
                resumeFile: null,
                jobs: [],
                profile: null,
                searchSummary: '',
                hasSearched: false,
                country: 'US'
            },

            // Actions for jobsForYou
            setJobsForYouFile: async (file) => {
                const serialized = await serializeFile(file);
                set((state) => ({
                    jobsForYou: {
                        ...state.jobsForYou,
                        resumeFile: serialized
                    }
                }));
            },

            clearJobsForYouFile: () => {
                set((state) => ({
                    jobsForYou: {
                        ...state.jobsForYou,
                        resumeFile: null
                    }
                }));
            },

            setJobsForYouData: (data) => {
                set((state) => ({
                    jobsForYou: {
                        ...state.jobsForYou,
                        ...data
                    }
                }));
            },

            resetJobsForYou: () => {
                set((state) => ({
                    jobsForYou: {
                        resumeFile: null,
                        jobs: [],
                        profile: null,
                        searchSummary: '',
                        hasSearched: false,
                        country: 'US'
                    }
                }));
            },

            // ─── Credits Slice ─────────────────────────────
            credits: {
                balance: 0,
                isAnimating: false,
                pendingDeduction: null,
            },

            auth: {
                isAuthenticated: false,
                email: '',
                name: '',
                picture: '',
                subscriptionTier: 'free',
                billingCycle: null,
                paidAccess: false,
                planExpiresAt: null,
                packCreditsBalance: 0,
            },

            setCredits: (balance) => set((state) => ({
                credits: { ...state.credits, balance }
            })),

            setAuthState: (authData) => set((state) => ({
                auth: {
                    ...state.auth,
                    isAuthenticated: true,
                    email: authData?.email || '',
                    name: authData?.name || '',
                    picture: authData?.picture || '',
                    subscriptionTier: authData?.subscription_tier || authData?.subscriptionTier || 'free',
                    billingCycle: authData?.billing_cycle || authData?.billingCycle || null,
                    paidAccess: Boolean(authData?.paid_access ?? authData?.paidAccess),
                    planExpiresAt: authData?.plan_expires_at || authData?.planExpiresAt || null,
                    packCreditsBalance: authData?.pack_credits_balance ?? authData?.packCreditsBalance ?? 0,
                }
            })),

            clearAuthState: () => set(() => ({
                auth: {
                    isAuthenticated: false,
                    email: '',
                    name: '',
                    picture: '',
                    subscriptionTier: 'free',
                    billingCycle: null,
                    paidAccess: false,
                    planExpiresAt: null,
                    packCreditsBalance: 0,
                }
            })),

            startCreditDeduction: (amount, feature) => set((state) => ({
                credits: {
                    ...state.credits,
                    isAnimating: true,
                    pendingDeduction: { amount, feature },
                }
            })),

            completeCreditDeduction: () => set((state) => ({
                credits: {
                    ...state.credits,
                    balance: state.credits.balance - (state.credits.pendingDeduction?.amount || 0),
                    isAnimating: false,
                    pendingDeduction: null,
                }
            })),

            // ==================== GLOBAL ACTIONS ====================

            /**
             * Clear all persisted data - useful for logout
             */
            clearAllData: () => {
                set({
                    resumeRating: {
                        resumeFile: null,
                        results: null,
                        showResults: false,
                        originalText: ''
                    },
                    tailorResume: {
                        resumeFile: null,
                        jobText: '',
                        results: null,
                        showResults: false
                    },
                    enhanceResume: {
                        resumeFile: null,
                        results: null,
                        showResults: false,
                        originalText: '',
                        missingKeywords: null,
                        inferredRole: ''
                    },
                    jobsForYou: {
                        resumeFile: null,
                        jobs: [],
                        profile: null,
                        searchSummary: '',
                        hasSearched: false,
                        country: 'US'
                    },
                    credits: {
                        balance: 0,
                        isAnimating: false,
                        pendingDeduction: null,
                    },
                    auth: {
                        isAuthenticated: false,
                        email: '',
                        name: '',
                        picture: '',
                        subscriptionTier: 'free',
                        paidAccess: false,
                        planExpiresAt: null,
                        packCreditsBalance: 0,
                    }
                });
            }
        }),
        {
            name: 'resumex-storage', // localStorage key
            partialize: (state) => ({
                // Only persist the raw state, not the deserialized files
                resumeRating: {
                    ...state.resumeRating,
                    // File is already serialized in state
                },
                tailorResume: {
                    ...state.tailorResume,
                    // File is already serialized in state
                },
                enhanceResume: {
                    ...state.enhanceResume,
                    // File is already serialized in state
                },
                jobsForYou: {
                    ...state.jobsForYou,
                    // File is already serialized in state
                },
                credits: state.credits,
                auth: state.auth,
            })
        }
    )
);

/**
 * Helper hook to get deserialized file from resumeRating state
 * @returns {Object} - { file, setFile, clearFile } with deserialized File object
 */
export const useResumeRatingFile = () => {
    const resumeFile = useAppStore((state) => state.resumeRating.resumeFile);
    const setResumeRatingFile = useAppStore((state) => state.setResumeRatingFile);
    const clearResumeRatingFile = useAppStore((state) => state.clearResumeRatingFile);

    return {
        file: deserializeFile(resumeFile),
        setFile: setResumeRatingFile,
        clearFile: clearResumeRatingFile
    };
};

/**
 * Helper hook to get deserialized file from tailorResume state
 * @returns {Object} - { file, setFile, clearFile } with deserialized File object
 */
export const useTailorResumeFile = () => {
    const resumeFile = useAppStore((state) => state.tailorResume.resumeFile);
    const setTailorResumeFile = useAppStore((state) => state.setTailorResumeFile);
    const clearTailorResumeFile = useAppStore((state) => state.clearTailorResumeFile);

    return {
        file: deserializeFile(resumeFile),
        setFile: setTailorResumeFile,
        clearFile: clearTailorResumeFile
    };
};

/**
 * Helper hook to get deserialized file from enhanceResume state
 * @returns {Object} - { file, setFile, clearFile } with deserialized File object
 */
export const useEnhanceResumeFile = () => {
    const resumeFile = useAppStore((state) => state.enhanceResume.resumeFile);
    const setEnhanceResumeFile = useAppStore((state) => state.setEnhanceResumeFile);
    const clearEnhanceResumeFile = useAppStore((state) => state.clearEnhanceResumeFile);

    const file = useMemo(() => deserializeFile(resumeFile), [resumeFile]);

    return {
        file,
        setFile: setEnhanceResumeFile,
        clearFile: clearEnhanceResumeFile
    };
};

/**
 * Helper hook to get deserialized file from jobsForYou state
 * @returns {Object} - { file, setFile, clearFile } with deserialized File object
 */
export const useJobsForYouFile = () => {
    const resumeFile = useAppStore((state) => state.jobsForYou.resumeFile);
    const setJobsForYouFile = useAppStore((state) => state.setJobsForYouFile);
    const clearJobsForYouFile = useAppStore((state) => state.clearJobsForYouFile);

    const file = useMemo(() => deserializeFile(resumeFile), [resumeFile]);

    return {
        file,
        setFile: setJobsForYouFile,
        clearFile: clearJobsForYouFile
    };
};

export default useAppStore;
