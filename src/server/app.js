const express = require('express');
const cors = require('cors');
const path = require('path');
const { streamController } = require('./streamController');

const app = express();

// Security Middleware
const allowedOrigins = process.env.ALLOWED_ORIGINS ? process.env.ALLOWED_ORIGINS.split(',') : ['*'];

// Configure CORS
app.use(cors({
    origin: allowedOrigins
}));

// Anti-hotlinking (Basic Referer Check)
const antiHotlink = (req, res, next) => {
    // Skip for direct browser navigation (often no referer) or if explicitly allowed
    // In production for video streaming, we might enforce that requests come from our own domain.
    // However, direct link sharing is part of the bot's usage.
    // So we primarily want to prevent other sites from embedding our stream.

    // If STRICT_SECURITY is enabled
    if (process.env.STRICT_SECURITY === 'true') {
        const referer = req.headers.referer;
        const host = req.headers.host;

        if (referer && !referer.includes(host)) {
             return res.status(403).send('Hotlinking is not allowed');
        }
    }
    next();
};

app.use(antiHotlink);
app.use(express.static(path.join(__dirname, '../../public')));

app.get('/watch', (req, res) => {
    const token = req.query.token;
    if (!token) {
        return res.status(400).send('Missing token');
    }
    res.sendFile(path.join(__dirname, '../../public/index.html'));
});

// Stream endpoint
app.get('/stream/:token', streamController);

// Transcode endpoint (for non-native formats)
const { transcodeController } = require('./transcodeController');
app.get('/transcode/:token', transcodeController);

module.exports = app;
