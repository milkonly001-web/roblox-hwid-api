import os
import threading
import asyncio
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
import discord
from discord.ext import commands

# 1. Flask App at Discord Bot Setup
app = Flask(__name__)
WHITELISTED_HWIDS = {}

# ANTI-CRACK: Lihim na password para sa API. Kailangan itong tugma sa ilalagay sa Roblox script!
SECRET_API_KEY = "IlagayMoDitoAngMahirapNaPassword123"

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

# CHANNEL IDs SETUP (Galing sa mga binigay mong links)
WHITELIST_CHANNEL_ID = 1530833403367264266  # Channel para sa Whitelist commands
LOGS_CHANNEL_ID = 1530829778373054535      # Channel para sa Logs at Activity

bot_loop = None

async def send_log_to_channel(guild_id, channel_id, message_text):
    if not channel_id:
        return
    guild = bot.get_guild(guild_id)
    if guild:
        channel = guild.get_channel(channel_id)
        if channel:
            await channel.send(message_text)

@app.route('/')
def home():
    return "Roblox HWID Whitelist System is Online 24/7!"

@app.route('/check', methods=['POST'])
def check_hwid():
    global bot_loop
    
    # ANTI-CRACK CHECK: Sinusuri kung may dalang tamang Authorization Header ang request galing sa Roblox
    auth_header = request.headers.get('Authorization')
    if auth_header != f"Bearer {SECRET_API_KEY}":
        return jsonify({"status": "error", "message": "Unauthorized access! Invalid API Key."}), 403

    data = request.json
    if not data:
        return jsonify({"status": "error", "message": "Invalid JSON data"}), 400
        
    hwid = data.get('hwid')
    guild_id = int(os.environ.get("DISCORD_GUILD_ID", "0"))
    
    if not hwid:
        return jsonify({"status": "error", "message": "Missing HWID"}), 400
        
    if hwid not in WHITELISTED_HWIDS:
        if guild_id and bot_loop:
            log_msg = f"❌ **Player API Denied (Not Whitelisted):**\n- **HWID:** `{hwid}`"
            asyncio.run_coroutine_threadsafe(send_log_to_channel(guild_id, LOGS_CHANNEL_ID, log_msg), bot_loop)
            
        return jsonify({"status": "error", "message": "HWID not whitelisted!"}), 403
        
    expiry_time = WHITELISTED_HWIDS[hwid]
    
    if datetime.now() > expiry_time:
        del WHITELISTED_HWIDS[hwid]
        if guild_id and bot_loop:
            log_msg = f"⚠️ **Player API Denied (Expired):**\n- **HWID:** `{hwid}`"
            asyncio.run_coroutine_threadsafe(send_log_to_channel(guild_id, LOGS_CHANNEL_ID, log_msg), bot_loop)
            
        return jsonify({"status": "error", "message": "Whitelist has expired!"}), 403
    
    if guild_id and bot_loop:
        log_msg = f"✅ **Player API Success:**\n- **HWID:** `{hwid}`"
        asyncio.run_coroutine_threadsafe(send_log_to_channel(guild_id, LOGS_CHANNEL_ID, log_msg), bot_loop)
        
    return jsonify({"status": "success", "message": "HWID is Whitelisted!"})

def run_flask():
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)

@bot.event
async def on_ready():
    global bot_loop
    bot_loop = asyncio.get_running_loop()
    print(f'Discord Bot is online as {bot.user.name}')

@bot.command()
async def whitelist(ctx, hwid: str, duration: int, unit: str):
    if ctx.channel.id != WHITELIST_CHANNEL_ID:
        await ctx.send(f"⚠️ Mangyaring gamitin ang command na ito sa tamang channel: <#{WHITELIST_CHANNEL_ID}>")
        return

    unit = unit.lower()
    
    if unit in ["days", "day", "d"]:
        expiry_time = datetime.now() + timedelta(days=duration)
        time_text = f"{duration} araw"
    elif unit in ["hours", "hour", "h"]:
        expiry_time = datetime.now() + timedelta(hours=duration)
        time_text = f"{duration} oras"
    else:
        await ctx.send("⚠️ Mali ang unit! Gamitin ang `days` o `hours`.")
        return

    WHITELISTED_HWIDS[hwid] = expiry_time
    formatted_time = expiry_time.strftime("%Y-%m-%d %H:%M:%S")
    
    await ctx.send(f"✅ **Matagumpay na nai-whitelist ang HWID!**")
    
    log_message = (
        f"📥 **NEW WHITELIST ADDED**\n"
        f"- **Admin:** {ctx.author.mention}\n"
        f"- **HWID:** `{hwid}`\n"
        f"- **Tagal:** {time_text}\n"
        f"- **Expiry:** `{formatted_time}`"
    )
    await send_log_to_channel(ctx.guild.id, LOGS_CHANNEL_ID, log_message)

@bot.command()
async def remove(ctx, hwid: str):
    if ctx.channel.id != WHITELIST_CHANNEL_ID:
        await ctx.send(f"⚠️ Mangyaring gamitin ang command na ito sa tamang channel: <#{WHITELIST_CHANNEL_ID}>")
        return

    if hwid in WHITELISTED_HWIDS:
        del WHITELISTED_HWIDS[hwid]
        await ctx.send(f"❌ **Naalis na sa whitelist ang HWID:** `{hwid}`")
        
        log_message = f"📤 **HWID REMOVED**\n- **Admin:** {ctx.author.mention}\n- **HWID:** `{hwid}`"
        await send_log_to_channel(ctx.guild.id, LOGS_CHANNEL_ID, log_message)
    else:
        await ctx.send(f"⚠️ Walang ganyang HWID sa database.")

# Patakbuhin ang Flask at Discord Bot nang sabay
if __name__ == '__main__':
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.start()
    
    DISCORD_TOKEN = "MTQzODM5NjI2OTM0MDEzNTQ0NA.GY2THG.MN3zWPCMo44A9TmFcNVlbfA2xD0ZpK_8RjAmgY"
    bot.run(DISCORD_TOKEN)
      
