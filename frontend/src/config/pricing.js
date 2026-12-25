// src/config/pricing.js

// Hackathon switch: Tailor to JD is free for every signed-in user.
// To bring the paywall back, set this to false and TAILOR_IS_FREE=false on the backend.
export const TAILOR_IS_FREE = true;

export const CREDITS_PER_FEATURE = {
    AI_REVIEW: 4,
    ENHANCE_RESUME: 3,
    JOB_MATCHES: 2,
    TAILOR_TO_JD: TAILOR_IS_FREE ? 0 : 4,
    RESUME_BUILDER: 2
};

export const PRICING_DATA = {
    INR: {
        currency: '₹',
        code: 'INR',
        plans: {
            weekly: { Free: 0, Starter: 59, Pro: 139, Max: 339 },
            monthly: { Free: 0, Starter: 149, Pro: 369, Max: 899 }
        },
        packs: {
            20: { price: 65, badge: null },
            60: { price: 179, badge: 'Popular' },
            120: { price: 349, badge: 'Best Value' },
            250: { price: 719, badge: 'Max Savings' }
        }
    },
    USD: {
        currency: '$',
        code: 'USD',
        plans: {
            weekly: { Free: 0, Starter: 2.99, Pro: 6.99, Max: 15.99 },
            monthly: { Free: 0, Starter: 6.99, Pro: 16.99, Max: 38.99 }
        },
        packs: {
            20: { price: 3.49, badge: null },
            60: { price: 9.99, badge: 'Popular' },
            120: { price: 18.99, badge: 'Best Value' },
            250: { price: 35.99, badge: 'Max Savings' }
        }
    },
    GBP: {
        currency: '£',
        code: 'GBP',
        plans: {
            weekly: { Free: 0, Starter: 2.29, Pro: 5.49, Max: 13.49 },
            monthly: { Free: 0, Starter: 5.49, Pro: 13.29, Max: 31.99 }
        },
        packs: {
            20: { price: 2.79, badge: null },
            60: { price: 7.99, badge: 'Popular' },
            120: { price: 14.99, badge: 'Best Value' },
            250: { price: 28.99, badge: 'Max Savings' }
        }
    },
    EUR: {
        currency: '€',
        code: 'EUR',
        plans: {
            weekly: { Free: 0, Starter: 2.69, Pro: 6.49, Max: 15.99 },
            monthly: { Free: 0, Starter: 6.49, Pro: 14.99, Max: 35.99 }
        },
        packs: {
            20: { price: 3.29, badge: null },
            60: { price: 9.29, badge: 'Popular' },
            120: { price: 17.49, badge: 'Best Value' },
            250: { price: 33.99, badge: 'Max Savings' }
        }
    },
    AUD: {
        currency: 'A$',
        code: 'AUD',
        plans: {
            weekly: { Free: 0, Starter: 3.79, Pro: 8.99, Max: 22.99 },
            monthly: { Free: 0, Starter: 8.99, Pro: 21.99, Max: 52.99 }
        },
        packs: {
            20: { price: 4.49, badge: null },
            60: { price: 12.99, badge: 'Popular' },
            120: { price: 24.49, badge: 'Best Value' },
            250: { price: 45.99, badge: 'Max Savings' }
        }
    },
    CAD: {
        currency: 'C$',
        code: 'CAD',
        plans: {
            weekly: { Free: 0, Starter: 3.79, Pro: 8.99, Max: 21.99 },
            monthly: { Free: 0, Starter: 8.99, Pro: 21.99, Max: 52.99 }
        },
        packs: {
            20: { price: 4.79, badge: null },
            60: { price: 13.49, badge: 'Popular' },
            120: { price: 24.99, badge: 'Best Value' },
            250: { price: 49.99, badge: 'Max Savings' }
        }
    },
    SGD: {
        currency: 'S$',
        code: 'SGD',
        plans: {
            weekly: { Free: 0, Starter: 3.29, Pro: 7.99, Max: 19.99 },
            monthly: { Free: 0, Starter: 7.99, Pro: 19.99, Max: 46.99 }
        },
        packs: {
            20: { price: 3.99, badge: null },
            60: { price: 11.49, badge: 'Popular' },
            120: { price: 21.49, badge: 'Best Value' },
            250: { price: 41.99, badge: 'Max Savings' }
        }
    },
    AED: {
        currency: 'AED ',
        code: 'AED',
        plans: {
            weekly: { Free: 0, Starter: 8.99, Pro: 21.99, Max: 54.99 },
            monthly: { Free: 0, Starter: 21.99, Pro: 54.99, Max: 129.99 }
        },
        packs: {
            20: { price: 10.99, badge: null },
            60: { price: 30.99, badge: 'Popular' },
            120: { price: 58.99, badge: 'Best Value' },
            250: { price: 114.99, badge: 'Max Savings' }
        }
    }
};

export const CREDITS_ALLOCATION = {
    weekly: {
        Starter: 20,
        Pro: 50,
        Max: 130
    },
    monthly: {
        Starter: 55,
        Pro: 140,
        Max: 350
    }
};
