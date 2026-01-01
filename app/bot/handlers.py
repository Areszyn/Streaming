import os
import uuid
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message
from app.storage import storage

router = Router()

@router.message(F.video | F.document)
async def handle_video(message: Message):
    file_id = None
    file_name = "video.mp4"
    file_size = 0

    if message.video:
        file_id = message.video.file_id
        file_name = message.video.file_name or f"video_{message.video.file_unique_id}.mp4"
        file_size = message.video.file_size
    elif message.document:
        if message.document.mime_type and message.document.mime_type.startswith("video/"):
            file_id = message.document.file_id
            file_name = message.document.file_name
            file_size = message.document.file_size
        else:
            await message.reply("Please send a valid video file.")
            return

    token = str(uuid.uuid4())
    storage.set(token, {
        "file_id": file_id,
        "file_name": file_name,
        "file_size": file_size
    })

    base_url = os.getenv("BASE_URL", "http://localhost:3000")
    link = f"{base_url}/watch?token={token}"

    await message.reply(f"Stream generated:\n{link}", reply_to_message_id=message.message_id)

@router.message(F.text == "/start")
async def start_command(message: Message):
    await message.reply("Welcome! Send me a video file to get a streaming link.")

async def start_bot(token: str):
    if not token:
        print("Bot token not provided. Bot disabled.")
        return None
    bot = Bot(token=token)
    dp = Dispatcher()
    dp.include_router(router)
    # We will start polling in the main loop or as a task
    return bot, dp
