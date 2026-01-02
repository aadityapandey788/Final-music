import asyncio
from pyrogram import Client, filters
from pyrogram.types import Message
from pytgcalls import PyTgCalls, StreamType
from pytgcalls.types.input_stream import AudioPiped
from pytgcalls.types.input_stream.quality import HighQualityAudio
import yt_dlp
import os
from collections import defaultdict

# Bot Configuration - APNI DETAILS YAHAN DALEIN
API_ID = "31383860"  # https://my.telegram.org se lein
API_HASH = "1b8bc9a91bbb52feb6e67ddca38e73dc"  # https://my.telegram.org se lein
BOT_TOKEN = "8582661542:AAF6uUTBoxPt_mCKGdVtuFmFvB8xBnaxiLI"  # @BotFather se lein

# Bot Initialize
app = Client("music_bot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)
call_py = PyTgCalls(app)

# Queue system har chat ke liye
queues = defaultdict(list)
currently_playing = {}

# YouTube se audio download
def download_audio(url):
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': 'downloads/%(id)s.%(ext)s',
        'quiet': True,
        'no_warnings': True,
        'extractaudio': True,
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
    }
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        audio_file = ydl.prepare_filename(info)
        audio_file = audio_file.rsplit(".", 1)[0] + ".mp3"
        return audio_file, info['title']

# YouTube search
def search_youtube(query):
    ydl_opts = {
        'format': 'bestaudio',
        'noplaylist': True,
        'quiet': True,
        'no_warnings': True,
        'default_search': 'ytsearch1',
    }
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(f"ytsearch1:{query}", download=False)
        if 'entries' in info:
            video = info['entries'][0]
            return video['webpage_url'], video['title']
    return None, None

# Music play karne ka function
async def play_next(chat_id):
    if chat_id in queues and queues[chat_id]:
        next_song = queues[chat_id].pop(0)
        audio_file = next_song['file']
        title = next_song['title']
        
        currently_playing[chat_id] = title
        
        await call_py.join_group_call(
            chat_id,
            AudioPiped(audio_file, HighQualityAudio()),
            stream_type=StreamType().pulse_stream
        )
        
        return title
    else:
        currently_playing.pop(chat_id, None)
        return None

# Start Command
@app.on_message(filters.command("start"))
async def start(client, message: Message):
    await message.reply_text(
        "🎵 **Music Bot Commands:**\n\n"
        "▶️ `/play <song name>` - Gaana play karo\n"
        "⏸️ `/pause` - Music pause karo\n"
        "▶️ `/resume` - Music resume karo\n"
        "⏭️ `/skip` - Next song play karo\n"
        "⏹️ `/stop` - Music band karo aur leave karo\n"
        "📜 `/queue` - Queue dekho\n"
        "🎵 `/current` - Current song dekho"
    )

# Play Command
@app.on_message(filters.command("play"))
async def play(client, message: Message):
    chat_id = message.chat.id
    
    if len(message.command) < 2:
        await message.reply_text("❌ Song ka naam dijiye!\nExample: `/play Kesariya`")
        return
    
    query = " ".join(message.command[1:])
    msg = await message.reply_text(f"🔍 **Searching:** {query}")
    
    try:
        # YouTube se search karo
        url, title = search_youtube(query)
        
        if not url:
            await msg.edit("❌ Song nahi mila!")
            return
        
        await msg.edit(f"⬇️ **Downloading:** {title}")
        
        # Audio download karo
        audio_file, title = download_audio(url)
        
        # Queue mein add karo
        queues[chat_id].append({'file': audio_file, 'title': title})
        
        # Agar already play ho raha hai to queue mein add kar do
        if chat_id in currently_playing:
            position = len(queues[chat_id])
            await msg.edit(f"✅ **Queue mein add hua:**\n{title}\n\n**Position:** #{position}")
        else:
            # Pehla song hai, direct play karo
            await msg.edit(f"▶️ **Playing:**\n{title}")
            await play_next(chat_id)
            
    except Exception as e:
        await msg.edit(f"❌ Error: {str(e)}")

# Pause Command
@app.on_message(filters.command("pause"))
async def pause(client, message: Message):
    chat_id = message.chat.id
    
    try:
        await call_py.pause_stream(chat_id)
        await message.reply_text("⏸️ **Music pause ho gaya!**")
    except Exception as e:
        await message.reply_text(f"❌ Error: {str(e)}")

# Resume Command
@app.on_message(filters.command("resume"))
async def resume(client, message: Message):
    chat_id = message.chat.id
    
    try:
        await call_py.resume_stream(chat_id)
        await message.reply_text("▶️ **Music resume ho gaya!**")
    except Exception as e:
        await message.reply_text(f"❌ Error: {str(e)}")

# Skip Command
@app.on_message(filters.command("skip"))
async def skip(client, message: Message):
    chat_id = message.chat.id
    
    try:
        await call_py.leave_group_call(chat_id)
        
        next_title = await play_next(chat_id)
        
        if next_title:
            await message.reply_text(f"⏭️ **Skipped!**\n\n▶️ **Ab play ho raha hai:**\n{next_title}")
        else:
            await message.reply_text("⏭️ **Skipped!**\nQueue mein aur songs nahi hain.")
            
    except Exception as e:
        await message.reply_text(f"❌ Error: {str(e)}")

# Stop Command
@app.on_message(filters.command("stop"))
async def stop(client, message: Message):
    chat_id = message.chat.id
    
    try:
        await call_py.leave_group_call(chat_id)
        queues[chat_id].clear()
        currently_playing.pop(chat_id, None)
        await message.reply_text("⏹️ **Music band ho gaya aur queue clear ho gayi!**")
    except Exception as e:
        await message.reply_text(f"❌ Error: {str(e)}")

# Queue Command
@app.on_message(filters.command("queue"))
async def queue(client, message: Message):
    chat_id = message.chat.id
    
    if chat_id not in queues or not queues[chat_id]:
        await message.reply_text("📜 **Queue empty hai!**")
        return
    
    queue_text = "📜 **Current Queue:**\n\n"
    for i, song in enumerate(queues[chat_id], 1):
        queue_text += f"{i}. {song['title']}\n"
    
    await message.reply_text(queue_text)

# Current Playing Command
@app.on_message(filters.command("current"))
async def current(client, message: Message):
    chat_id = message.chat.id
    
    if chat_id in currently_playing:
        await message.reply_text(f"🎵 **Currently Playing:**\n{currently_playing[chat_id]}")
    else:
        await message.reply_text("❌ Koi song play nahi ho raha!")

# Stream end hone par next song play karo
@call_py.on_stream_end()
async def on_stream_end(client, update):
    chat_id = update.chat_id
    next_title = await play_next(chat_id)
    
    # Agar next song hai to notification bhejo (optional)
    if next_title:
        await app.send_message(chat_id, f"▶️ **Next song:**\n{next_title}")

# Bot start karo
async def main():
    # Downloads folder banao
    os.makedirs("downloads", exist_ok=True)
    
    await call_py.start()
    print("✅ Music Bot start ho gaya!")
    await app.start()
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())