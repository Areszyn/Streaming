# Telegram Video Streamer Bot

## Architecture
The system consists of three main components designed to be stateless and scalable.

### 1. Telegram Bot (`src/bot`)
- **Framework**: Telegraf.js
- **Functionality**:
  - Listens for `video` and `document` messages.
  - Extracts `file_id` and metadata.
  - Generates a UUID token.
  - Stores the `token -> file_id` mapping. (In production, use Redis/Database).
  - Replies with a streaming link: `https://your-domain.com/watch?token=...`.

### 2. Backend Server (`src/server`)
- **Framework**: Express.js
- **Functionality**:
  - **`/watch?token=...`**: Serves the HTML frontend.
  - **`/stream/:token`**: Handles the video stream.
    - Resolves the `token` to `file_id`.
    - Queries Telegram API (`getFile`) to get the temporary download path.
    - Proxies the video stream from Telegram's servers to the client.
    - **Optimization**: Supports HTTP Range requests (`206 Partial Content`). This allows the browser to seek forward/backward without downloading the entire file. It effectively "pipes" the data from Telegram to the user.

### 3. Frontend (`public`)
- **Library**: Video.js (HTML5 Player)
- **Functionality**:
  - Parses the `token` from the URL.
  - Requests the video stream from the backend.
  - Provides a rich UI with seek bar, volume, and fullscreen controls.

## Folder Structure
```
.
├── public/
│   └── index.html       # Frontend player
├── src/
│   ├── bot/
│   │   └── bot.js       # Telegram Bot logic
│   ├── server/
│   │   ├── app.js       # Express App setup
│   │   ├── index.js     # Entry point (to be created)
│   │   └── streamController.js # Streaming logic
│   └── store.js         # In-memory storage (replace with Redis for prod)
├── tests/
│   └── simulate_flow.js # Logic verification script
├── package.json
└── AGENTS.md
```

## Deployment Steps

### 1. Prerequisites
- **Node.js** (v18+)
- **Telegram Bot Token**: Get one from [@BotFather](https://t.me/BotFather).
- **Domain**: HTTPS is recommended for production.

### 2. Installation
```bash
git clone <repo_url>
cd telegram-video-streamer
npm install
```

### 3. Configuration
Create a `.env` file:
```env
BOT_TOKEN=your_telegram_bot_token
BASE_URL=https://your-domain.com
PORT=3000
# Optional: Local Bot API Server for files > 20MB (Standard API Limit)
# TELEGRAM_API_ROOT=http://localhost:8081
```

### 4. Running Locally
```bash
npm start
```

### 5. Docker Deployment
Create a `Dockerfile`:
```dockerfile
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install --production
COPY . .
EXPOSE 3000
CMD ["npm", "start"]
```

Build and run:
```bash
docker build -t video-stream-bot .
docker run -d -p 3000:3000 --env-file .env video-stream-bot
```

### 6. Handling Large Files (>20MB)
The standard Telegram Bot API limits `getFile` downloads to 20MB. To stream larger files (up to 2GB or 4GB), you **must** use a [Local Bot API Server](https://core.telegram.org/bots/api#using-a-local-bot-api-server).

1.  Run the local Telegram Bot API server.
2.  Set `TELEGRAM_API_ROOT` in `.env` to your local server address (e.g., `http://localhost:8081`).
3.  The backend will automatically switch to using the local server for file path resolution and downloading.
