const app = require('./app');
const { setupBot } = require('../bot/bot');
require('dotenv').config();

const PORT = process.env.PORT || 3000;

// Start Bot
const bot = setupBot();
if (bot) {
    bot.launch().then(() => {
        console.log('Telegram Bot started');
    }).catch(err => {
        console.error('Failed to start bot:', err);
    });

    // Graceful stop for bot
    process.once('SIGINT', () => bot.stop('SIGINT'));
    process.once('SIGTERM', () => bot.stop('SIGTERM'));
}

// Start Server
app.listen(PORT, () => {
    console.log(`Server running on port ${PORT}`);
});
