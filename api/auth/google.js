const { OAuth2Client } = require('google-auth-library');
const jwt = require('jsonwebtoken');

// CORS headers configuration
const ALLOWED_ORIGINS = [
    'https://rizzumex.vercel.app',
    'http://localhost:5173'
];

const getCorsHeaders = (origin) => {
    const allowedOrigin = ALLOWED_ORIGINS.includes(origin) ? origin : ALLOWED_ORIGINS[0];
    return {
        'Access-Control-Allow-Origin': allowedOrigin,
        'Access-Control-Allow-Methods': 'POST, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type, Authorization',
        'Access-Control-Max-Age': '86400'
    };
};

module.exports = async (req, res) => {
    const origin = req.headers.origin;
    const corsHeaders = getCorsHeaders(origin);

    // Handle CORS preflight
    if (req.method === 'OPTIONS') {
        res.set(corsHeaders);
        res.status(200).end();
        return;
    }

    // Set CORS headers for all responses
    Object.entries(corsHeaders).forEach(([key, value]) => {
        res.set(key, value);
    });

    // Only accept POST requests
    if (req.method !== 'POST') {
        res.status(405).json({ ok: false, error: 'Method not allowed' });
        return;
    }

    try {
        const { credential } = req.body;

        if (!credential) {
            res.status(400).json({ ok: false, error: 'Missing credential' });
            return;
        }

        // Verify Google ID token
        const client = new OAuth2Client(process.env.GOOGLE_CLIENT_ID);

        const ticket = await client.verifyIdToken({
            idToken: credential,
            audience: process.env.GOOGLE_CLIENT_ID
        });

        const payload = ticket.getPayload();

        if (!payload) {
            res.status(401).json({ ok: false, error: 'Invalid token' });
            return;
        }

        // Extract user info
        const { sub, email, name, picture } = payload;

        if (!email) {
            res.status(400).json({ ok: false, error: 'Email not provided' });
            return;
        }

        // Create JWT with 7-day expiry
        const token = jwt.sign(
            {
                sub,
                email,
                name,
                picture
            },
            process.env.APP_JWT_SECRET,
            { expiresIn: '7d' }
        );

        // Return success response
        res.status(200).json({
            ok: true,
            token,
            user: {
                email,
                name,
                picture
            }
        });

    } catch (error) {
        console.error('Google auth error:', error);
        res.status(401).json({
            ok: false,
            error: 'Authentication failed',
            message: error.message
        });
    }
};
