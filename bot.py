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

SECRET_API_KEY = "Jdomasig14Jdomasig90Jdomasig80"

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

WHITELIST_CHANNEL_ID = 1530833403367264266  # Channel para sa Whitelist commands
LOGS_CHANNEL_ID = 1530829778373054535      # Channel para sa Logs at Activity

bot_loop = None

async def send_log_to_channel(guild_id, channel_id, embed_msg):
    if not channel_id:
        return
    guild = bot.get_guild(guild_id)
    if guild:
        channel = guild.get_channel(channel_id)
        if channel:
            await channel.send(embed=embed_msg)

@app.route('/')
def home():
    return "Roblox HWID Whitelist System is Online 24/7!"

@app.route('/check', methods=['POST'])
def check_hwid():
    global bot_loop
    
    auth_header = request.headers.get('Authorization')
    if auth_header != f"Bearer {SECRET_API_KEY}":
        return jsonify({"status": "error", "message": "Unauthorized access!"}), 403

    data = request.json
    if not data:
        return jsonify({"status": "error", "message": "Invalid JSON data"}), 400
        
    hwid = data.get('hwid')
    guild_id = int(os.environ.get("DISCORD_GUILD_ID", "0"))
    
    if not hwid:
        return jsonify({"status": "error", "message": "Missing HWID"}), 400
        
    if hwid not in WHITELISTED_HWIDS:
        if guild_id and bot_loop:
            embed = discord.Embed(
                title="❌ HWID Access Denied",
                description=f"**Reason:** Not Whitelisted\n**HWID:** `{hwid}`",
                color=discord.Color.red(),
                timestamp=datetime.now()
            )
            asyncio.run_coroutine_threadsafe(send_log_to_channel(guild_id, LOGS_CHANNEL_ID, embed), bot_loop)
            
        return jsonify({"status": "error", "message": "HWID not whitelisted!"}), 403
        
    expiry_time = WHITELISTED_HWIDS[hwid]
    
    if datetime.now() > expiry_time:
        del WHITELISTED_HWIDS[hwid]
        if guild_id and bot_loop:
            embed = discord.Embed(
                title="⚠️ HWID Access Expired",
                description=f"**Reason:** Whitelist Expired\n**HWID:** `{hwid}`",
                color=discord.Color.orange(),
                timestamp=datetime.now()
            )
            asyncio.run_coroutine_threadsafe(send_log_to_channel(guild_id, LOGS_CHANNEL_ID, embed), bot_loop)
            
        return jsonify({"status": "error", "message": "Whitelist has expired!"}), 403
    
    if guild_id and bot_loop:
        embed = discord.Embed(
            title="✅ HWID Access Granted",
            description=f"**HWID:** `{hwid}`",
            color=discord.Color.green(),
            timestamp=datetime.now()
        )
        asyncio.run_coroutine_threadsafe(send_log_to_channel(guild_id, LOGS_CHANNEL_ID, embed), bot_loop)
        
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
        time_text = f"{duration} Araw"
    elif unit in ["hours", "hour", "h"]:
        expiry_time = datetime.now() + timedelta(hours=duration)
        time_text = f"{duration} Oras"
    else:
        await ctx.send("⚠️ Mali ang unit! Gamitin ang `days` o `hours`.")
        return

    WHITELISTED_HWIDS[hwid] = expiry_time
    formatted_time = expiry_time.strftime("%Y-%m-%d %H:%M:%S")
    
    # Sukat at porma ng Embed para sa Whitelist Success
    embed = discord.Embed(
        title="🔒 HWID Whitelist System",
        color=discord.Color.blue(),
        timestamp=datetime.now()
    )
    embed.add_field(name="Status", value="✅ Matagumpay na nai-whitelist!", inline=False)
    embed.add_field(name="Admin", value=ctx.author.mention, inline=True)
    embed.add_field(name="Tagal", value=time_text, inline=True)
    embed.add_field(name="HWID", value=f"`{hwid}`", inline=False)
    embed.add_field(name="Expiry Date", value=f"`{formatted_time}`", inline=False)
    embed.set_footer(text="Roblox Automation System")

    await ctx.send(embed=embed)
    await send_log_to_channel(ctx.guild.id, LOGS_CHANNEL_ID, embed)

@bot.command()
async def remove(ctx, hwid: str):
    if ctx.channel.id != WHITELIST_CHANNEL_ID:
        await ctx.send(f"⚠️ Mangyaring gamitin ang command na ito sa tamang channel: <#{WHITELIST_CHANNEL_ID}>")
        return

    if hwid in WHITELISTED_HWIDS:
        del WHITELISTED_HWIDS[hwid]
        
        embed = discord.Embed(
            title="🗑️ HWID Removed",
            color=discord.Color.red(),
            timestamp=datetime.now()
        )
        embed.add_field(name="Admin", value=ctx.author.mention, inline=True)
        embed.add_field(name="Inalis na HWID", value=f"`{hwid}`", inline=False)
        
        await ctx.send(embed=embed)
        await send_log_to_channel(ctx.guild.id, LOGS_CHANNEL_ID, embed)
    else:
        await ctx.send(f"⚠️ Walang ganyang HWID sa database.")

if __name__ == '__main__':
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.start()
    
    DISCORD_TOKEN = "MTQzODM5NjI2OTM0MDEzNTQ0NA.GY2THG.MN3zWPCMo44A9TmFcNVlbfA2xD0ZpK_8RjAmgY"
    bot.run(DISCORD_TOKEN)
      
