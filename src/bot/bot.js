const { Telegraf } = require('telegraf');
const store = require('../store');
const { v4: uuidv4 } = require('uuid');

const setupBot = () => {
    if (!process.env.BOT_TOKEN) {
        console.warn("BOT_TOKEN is not set. Bot will not start.");
        return null;
    }
    const bot = new Telegraf(process.env.BOT_TOKEN);

    bot.start((ctx) => ctx.reply('Welcome! Send me a video to get a streaming link.'));

    bot.on(['video', 'document'], async (ctx) => {
        const message = ctx.message;
        let fileId, fileName, fileSize;

        if (message.video) {
            fileId = message.video.file_id;
            fileName = message.video.file_name || `video_${Date.now()}.mp4`;
            fileSize = message.video.file_size;
        } else if (message.document) {
             const mime = message.document.mime_type;
             if (mime && !mime.startsWith('video/')) {
                 return ctx.reply('Please send a video file.');
             }
            fileId = message.document.file_id;
            fileName = message.document.file_name || `video_${Date.now()}`;
            fileSize = message.document.file_size;
        } else {
            return;
        }

        const token = uuidv4();
        // Store metadata.
        store.set(token, { fileId, fileName, fileSize });

        const baseUrl = process.env.BASE_URL || 'http://localhost:3000';
        const streamUrl = `${baseUrl}/watch?token=${token}`;

        try {
            await ctx.reply(`Stream your video here:\n${streamUrl}`, {
                reply_to_message_id: message.message_id
            });
        } catch (error) {
            console.error('Error replying to user:', error);
        }
    });

    return bot;
};

module.exports = { setupBot };
