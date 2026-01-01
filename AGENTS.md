# Telegram Video Streamer Bot (Python)

## Architecture
The system is built with Python 3 and consists of:

### 1. Telegram Bot (`app/bot`)
- **Framework**: `aiogram` (Async).
- **Functionality**:
  - Handles `video` and `document` uploads.
  - Stores metadata in a thread-safe `TokenStorage` (in-memory with TTL).
  - Generates secure streaming links.

### 2. Backend Server (`app/server`)
- **Framework**: `FastAPI`.
- **Functionality**:
  - **`/stream/{token}`**: Proxies the video file from Telegram's servers.
    - Uses `aiohttp` for async streaming.
    - Handles `Range` headers for seeking (`206 Partial Content`).
  - **`/transcode/{token}`**: Transcodes video on-the-fly using `ffmpeg`.
    - Outputs fragmented MP4 stream.
    - Useful for MKV/AVI files not supported natively by browsers.
  - **Static Files**: Serves the frontend.

### 3. Frontend (`app/static`)
- **Library**: Video.js.
- **Features**: Toggle between Direct Stream (Proxy) and Transcoding Mode.

## Folder Structure
```
.
├── app/
│   ├── bot/
│   │   └── handlers.py    # Bot logic
│   ├── server/
│   │   └── api.py         # FastAPI app & endpoints
│   ├── static/
│   │   └── index.html     # Frontend
│   ├── storage.py         # In-memory token store
│   └── stream_utils.py    # Streaming & FFMpeg logic
├── tests/
│   └── test_flow.py
├── requirements.txt
└── AGENTS.md
```

## Deployment Steps

### 1. Prerequisites
- Python 3.9+
- FFmpeg installed (`apt install ffmpeg`)
- Telegram Bot Token

### 2. Installation
```bash
pip install -r requirements.txt
```

### 3. Configuration (.env)
```env
BOT_TOKEN=your_bot_token
BASE_URL=https://your-domain.com
# Optional: Local Bot API
# TELEGRAM_API_ROOT=http://localhost:8081
```

### 4. Running
```bash
uvicorn app.server.api:app --host 0.0.0.0 --port 3000
```
This command starts both the FastAPI server and the Telegram Bot (polling mode) via the lifespan manager.

### 5. Docker Deployment
```dockerfile
FROM python:3.9-slim

# Install ffmpeg
RUN apt-get update && \
    apt-get install -y ffmpeg && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "app.server.api:app", "--host", "0.0.0.0", "--port", "3000"]
```
