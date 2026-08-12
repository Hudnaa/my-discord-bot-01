import discord
from discord.ext import commands
from discord import app_commands
import os
import threading
import logging
import asyncio
from flask import Flask

# ========== ตั้งค่า Logging ==========
logging.basicConfig(level=logging.INFO)

# ========== Web Server ==========
app = Flask(__name__)

@app.route('/')
@app.route('/ping')
def ping():
    return "Bot is running!", 200

def run_web():
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)

# ========== Discord Bot ==========
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f'✅ บอท {bot.user} พร้อมทำงานแล้ว')
    try:
        await bot.tree.sync()
        print('✅ ซิงค์ Slash Command สำเร็จ')
    except Exception as e:
        print(f'❌ ซิงค์ผิดพลาด: {e}')

@bot.event
async def on_error(event, *args, **kwargs):
    """ดัก Error ทั่วไปไม่ให้บอทดับ"""
    print(f'⚠️ เกิด Error ใน {event}: {args}')

@bot.tree.command(name="ประกาศ", description="ประกาศข้อความพร้อม @everyone (แนบรูป/ลิงก์ได้)")
@app_commands.describe(
    ข้อความ="ข้อความที่ต้องการประกาศ",
    รูปภาพ="แนบรูปภาพประกอบ (ไม่บังคับ)",
    ลิงก์="แปะลิงก์เว็บไซต์ (ไม่บังคับ)"
)
async def announce(
    interaction: discord.Interaction,
    ข้อความ: str,
    รูปภาพ: discord.Attachment = None,
    ลิงก์: str = None
):
    try:
        if not interaction.guild.me.guild_permissions.mention_everyone:
            await interaction.response.send_message(
                "❌ บอทไม่มีสิทธิ์ใช้ @everyone",
                ephemeral=True
            )
            return

        content = f"@everyone {ข้อความ}"

        if ลิงก์:
            if not ลิงก์.startswith(('http://', 'https://')):
                await interaction.response.send_message(
                    "⚠️ ลิงก์ไม่ถูกต้อง ต้องขึ้นต้นด้วย http:// หรือ https://",
                    ephemeral=True
                )
                return
            content += f"\n\n🔗 {ลิงก์}"

        if รูปภาพ is not None:
            if not รูปภาพ.content_type or not รูปภาพ.content_type.startswith('image/'):
                await interaction.response.send_message(
                    "⚠️ ไฟล์ที่แนบไม่ใช่รูปภาพ",
                    ephemeral=True
                )
                return

            await interaction.response.send_message(
                content=content,
                file=await รูปภาพ.to_file()
            )
        else:
            await interaction.response.send_message(content=content)

    except Exception as e:
        print(f"❌ Error ในคำสั่งประกาศ: {e}")
        # ถ้ายังไม่ได้ตอบ ให้ตอบ error
        if not interaction.response.is_done():
            await interaction.response.send_message(
                f"❌ เกิดข้อผิดพลาด: {e}",
                ephemeral=True
            )

# ========== รันทั้ง Web และ Bot ==========
def run_bot():
    token = os.environ.get('DISCORD_TOKEN')
    if not token:
        print("❌ ไม่พบ DISCORD_TOKEN")
        return

    # ใช้ bot.run() ที่มี auto-reconnect อยู่แล้ว
    # แต่เพิ่มการ retry หาก disconnect
    while True:
        try:
            bot.run(token, reconnect=True)
        except Exception as e:
            print(f"❌ บอท Crash: {e}")
            print("🔄 กำลัง restart ใน 10 วินาที...")
            import time
            time.sleep(10)

if __name__ == "__main__":
    # รัน Flask ใน Thread
    web_thread = threading.Thread(target=run_web)
    web_thread.daemon = True
    web_thread.start()

    # รันบอทใน main thread
    run_bot()
