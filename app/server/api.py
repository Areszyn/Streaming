import os
import asyncio
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.storage import storage
from app.stream_utils import get_telegram_file_url, get_stream_info, transcode_stream_generator
from app.bot.handlers import start_bot

# Global cache for static content
static_content_cache = {}

# Static directory path
static_dir = os.path.join(os.path.dirname(__file__), "../static")

# Lifecycle manager for Bot and Cleanup
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    # Pre-load static content
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r") as f:
            static_content_cache["index.html"] = f.read()

    bot_token = os.getenv("BOT_TOKEN")
    cleanup_task = asyncio.create_task(storage.start_cleanup_loop())

    bot_task = None
    bot_instance = None
    if bot_token:
        try:
            bot, dp = await start_bot(bot_token)
            bot_instance = bot
            # Start polling in background
            # Note: polling in same loop as FastAPI
            bot_task = asyncio.create_task(dp.start_polling(bot))
            print("Bot started polling.")
        except Exception as e:
            print(f"Failed to start bot: {e}")

    yield

    # Shutdown
    cleanup_task.cancel()
    if bot_task:
        bot_task.cancel()
    if bot_instance:
        await bot_instance.session.close()

app = FastAPI(lifespan=lifespan)

# CORS
origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security: Anti-Hotlinking
@app.middleware("http")
async def anti_hotlinking(request: Request, call_next):
    if os.getenv("STRICT_SECURITY", "false").lower() == "true":
        referer = request.headers.get("referer")
        host = request.headers.get("host")
        # Allow requests with no referer (direct access) or referer matching host
        if referer and host and host not in referer:
             # Basic check, can be expanded to allow list of domains
             return Response(content="Hotlinking forbidden", status_code=403)
    response = await call_next(request)
    return response

# Mount Static
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/watch", response_class=HTMLResponse)
async def watch(token: str):
    if not storage.get(token):
        return HTMLResponse("<h1>Invalid or Expired Token</h1>", status_code=404)

    # Serve index.html from cache
    content = static_content_cache.get("index.html")
    if content:
        return content

    # Fallback if not cached for some reason
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r") as f:
            return f.read()

    return "Player not found"

@app.get("/stream/{token}")
async def stream_video(token: str, request: Request):
    data = storage.get(token)
    if not data:
        raise HTTPException(status_code=404, detail="Token not found or expired")

    try:
        url = await get_telegram_file_url(data["file_id"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    range_header = request.headers.get("Range")

    session, resp = await get_stream_info(url, range_header)

    # If upstream returns 416, we should relay that or handle 416
    if resp.status == 416:
        await session.close()
        return Response(status_code=416, content="Range Not Satisfiable")

    if resp.status >= 400:
        content = await resp.read()
        await session.close()
        raise HTTPException(status_code=resp.status, detail=f"Upstream error: {content}")

    # Create a generator that yields data and closes session at end
    async def iter_file():
        try:
            async for chunk in resp.content.iter_chunked(1024 * 64):
                yield chunk
        finally:
            await session.close()

    response_headers = {
        "Content-Type": data.get("file_name", "video/mp4").endswith(".mp4") and "video/mp4" or "application/octet-stream",
        "Accept-Ranges": "bytes"
    }

    if "Content-Length" in resp.headers:
        response_headers["Content-Length"] = resp.headers["Content-Length"]
    if "Content-Range" in resp.headers:
        response_headers["Content-Range"] = resp.headers["Content-Range"]

    return StreamingResponse(
        iter_file(),
        status_code=resp.status,
        headers=response_headers
    )

@app.get("/transcode/{token}")
async def transcode_video(token: str):
    data = storage.get(token)
    if not data:
        raise HTTPException(status_code=404, detail="Token not found or expired")

    try:
        url = await get_telegram_file_url(data["file_id"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return StreamingResponse(
        transcode_stream_generator(url),
        media_type="video/mp4",
        headers={"Content-Disposition": "inline; filename=video.mp4"}
    )
