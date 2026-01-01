const axios = require('axios');
const store = require('../store');
const path = require('path');

// Simple mime type map to avoid extra dependency if not needed,
// or I can try to require mime-types if I add it to package.json.
// For now, a simple map is safer given the environment issues.
const getMimeType = (filename) => {
    const ext = path.extname(filename).toLowerCase();
    const map = {
        '.mp4': 'video/mp4',
        '.mkv': 'video/x-matroska',
        '.avi': 'video/x-msvideo',
        '.mov': 'video/quicktime',
        '.webm': 'video/webm',
        '.flv': 'video/x-flv',
        '.wmv': 'video/x-ms-wmv'
    };
    return map[ext] || 'application/octet-stream';
};

const getTelegramFileUrl = async (fileId) => {
    const botToken = process.env.BOT_TOKEN;
    if (!botToken) throw new Error('BOT_TOKEN not set');

    const apiUrl = process.env.TELEGRAM_API_ROOT
        ? `${process.env.TELEGRAM_API_ROOT}/bot${botToken}/getFile`
        : `https://api.telegram.org/bot${botToken}/getFile`;

    try {
        const response = await axios.get(apiUrl, { params: { file_id: fileId } });
        if (!response.data.ok) {
            throw new Error(`Telegram API Error: ${response.data.description}`);
        }
        const filePath = response.data.result.file_path;

        const fileRoot = process.env.TELEGRAM_API_ROOT
            ? `${process.env.TELEGRAM_API_ROOT}/file/bot${botToken}`
            : `https://api.telegram.org/file/bot${botToken}`;

        return `${fileRoot}/${filePath}`;
    } catch (error) {
        console.error('Error fetching file path:', error.message);
        throw error;
    }
};

const streamController = async (req, res) => {
    const token = req.params.token;
    const fileData = store.get(token);

    if (!fileData) {
        return res.status(404).send('Invalid or expired token');
    }

    try {
        const telegramUrl = await getTelegramFileUrl(fileData.fileId);
        const mimeType = getMimeType(fileData.fileName);

        // Proxy the request to Telegram
        // We need to forward Range headers to support seeking

        const headers = {};
        if (req.headers.range) {
            headers['Range'] = req.headers.range;
        }

        const response = await axios({
            method: 'get',
            url: telegramUrl,
            responseType: 'stream',
            headers: headers
        });

        // Set response headers
        res.set('Content-Type', mimeType);

        if (response.headers['content-length']) {
            res.set('Content-Length', response.headers['content-length']);
        }
        if (response.headers['content-range']) {
            res.set('Content-Range', response.headers['content-range']);
            res.status(206);
        } else {
            res.status(200);
        }
        if (response.headers['accept-ranges']) {
            res.set('Accept-Ranges', response.headers['accept-ranges']);
        }

        // Pipe data
        response.data.pipe(res);

        // Cleanup on client disconnect
        res.on('close', () => {
            if (response.data && typeof response.data.destroy === 'function') {
                response.data.destroy();
            }
        });

        response.data.on('error', (err) => {
            console.error('Stream error:', err);
            res.end();
        });

    } catch (error) {
        console.error('Error streaming file:', error.message);
        if (error.response && error.response.status === 416) {
             res.status(416).send('Range Not Satisfiable');
        } else {
             res.status(500).send('Error streaming file');
        }
    }
};

module.exports = { streamController, getTelegramFileUrl };
