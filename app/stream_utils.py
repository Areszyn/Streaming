import aiohttp
import asyncio
import os
import re

# Range Parsing Helper
def parse_range_header(range_header: str, file_size: int):
    """
    Parses a Range header and returns (start, end, length).
    Returns (0, file_size-1, file_size) if invalid or missing.
    """
    if not range_header:
        return 0, file_size - 1, file_size

    unit, ranges = range_header.split("=", 1)
    if unit != "bytes":
        return 0, file_size - 1, file_size

    r = ranges.split(",")[0]  # Support only first range
    start_str, end_str = r.split("-")

    start = int(start_str) if start_str else 0
    end = int(end_str) if end_str else file_size - 1

    if start >= file_size:
        return 0, file_size - 1, file_size

    return start, end, (end - start + 1)

async def get_telegram_file_url(file_id: str) -> str:
    bot_token = os.getenv("BOT_TOKEN")
    api_root = os.getenv("TELEGRAM_API_ROOT", "https://api.telegram.org")

    # Check if we are using local bot api server
    # Format:
    #   Public: https://api.telegram.org/bot<token>/getFile?file_id=...
    #   Download: https://api.telegram.org/file/bot<token>/<path>

    async with aiohttp.ClientSession() as session:
        url = f"{api_root}/bot{bot_token}/getFile"
        async with session.get(url, params={"file_id": file_id}) as resp:
            data = await resp.json()
            if not data.get("ok"):
                raise ValueError(f"Telegram API Error: {data.get('description')}")

            file_path = data["result"]["file_path"]

            # Construct download URL
            # If using local server, usually it's http://host:port/file/bot<token>/<path>
            # If public, https://api.telegram.org/file/bot<token>/<path>

            # The api_root might handle /bot<token> or just be the root.
            # Assuming api_root is like "https://api.telegram.org" or "http://localhost:8081"

            return f"{api_root}/file/bot{bot_token}/{file_path}"

async def proxy_stream_generator(url: str, range_header: str = None):
    """
    Generator that streams data from the upstream URL.
    """
    headers = {}
    if range_header:
        headers["Range"] = range_header

    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as resp:
            # Yield status and headers first?
            # FastAPI StreamingResponse takes a generator of content.
            # We need to capture headers to pass them to FastAPI response outside the generator usually,
            # BUT StreamingResponse runs the generator when response starts.
            # We need a way to return headers + generator.
            # This function will just return the response object to the caller so they can inspect headers,
            # or we wrap it.

            # Actually, proper way in FastAPI for proxying:
            # We can't easily return the upstream headers if we yield the body.
            # So the caller should call `aiohttp` get request, inspect headers, set response headers,
            # and then iterate the content.
            pass

# Revised approach: The controller will handle the aiohttp request.
# We put helper logic here.

async def get_stream_info(url: str, range_header: str = None):
    """
    Initiates the request and returns the (response_context, status, headers).
    """
    session = aiohttp.ClientSession()
    headers = {}
    if range_header:
        headers["Range"] = range_header

    resp = await session.get(url, headers=headers)
    return session, resp

async def transcode_stream_generator(url: str):
    """
    Runs ffmpeg to transcode the video to fragmented MP4.
    """
    # -movflags frag_keyframe+empty_moov+default_base_moof
    # This enables fragmented MP4 suitable for streaming.
    cmd = [
        "ffmpeg",
        "-i", url,
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-c:a", "aac",
        "-f", "mp4",
        "-movflags", "frag_keyframe+empty_moov+default_base_moof",
        "-pipe:1"
    ]

    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL
    )

    try:
        while True:
            chunk = await process.stdout.read(1024 * 64)
            if not chunk:
                break
            yield chunk
    finally:
        if process.returncode is None:
            process.kill()
