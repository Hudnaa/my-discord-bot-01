import discord
from discord.ext import commands
from discord import app_commands
import os
import threading
import time
from flask import Flask
from datetime import datetime

# ========== Web Server (ให้ UptimeRobot ปั๊ม) ==========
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
async def on_disconnect():
    print("⚠️ บอท Disconnect แล้ว!")

@bot.event
async def on_resumed():
    print("✅ บอทเชื่อมต่อใหม่แล้ว")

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
        # เช็คสิทธิ์ @everyone
        if not interaction.guild.me.guild_permissions.mention_everyone:
            await interaction.response.send_message(
                "❌ บอทไม่มีสิทธิ์ใช้ @everyone",
                ephemeral=True
            )
            return

        # ตรวจสอบลิงก์
        if ลิงก์ and not ลิงก์.startswith(('http://', 'https://')):
            await interaction.response.send_message(
                "⚠️ ลิงก์ไม่ถูกต้อง ต้องขึ้นต้นด้วย http:// หรือ https://",
                ephemeral=True
            )
            return

        # ตรวจสอบรูปภาพ
        if รูปภาพ and not รูปภาพ.content_type.startswith('image/'):
            await interaction.response.send_message(
                "⚠️ ไฟล์ที่แนบไม่ใช่รูปภาพ",
                ephemeral=True
            )
            return

        # ========== สร้างการ์ดสีฟ้าสวยๆ ==========
        announcer_name = interaction.user.display_name
        now = datetime.now()
        time_str = now.strftime("%H:%M")
        date_str = "วันนี้"

        # สร้าง Embed สีฟ้า (เปลี่ยนสีได้ตรงนี้)
        embed = discord.Embed(
            title="✨ ประกาศจากแอดมิน ✨",
            description=ข้อความ,
            color=0x00BFFF  # สีฟ้าเจิดจ้า (Deep Sky Blue)
        )

        # ถ้ามีลิงก์
        if ลิงก์:
            embed.add_field(
                name="🔗 ลิงก์เพิ่มเติม",
                value=f"[คลิกที่นี่]({ลิงก์})",
                inline=False
            )

        # ตั้งชื่อผู้ประกาศพร้อมรูปโปรไฟล์
        embed.set_author(
            name=announcer_name,
            icon_url=interaction.user.avatar.url if interaction.user.avatar else None
        )

        # ตั้งส่วนท้าย (เวลา)
        embed.set_footer(
            text=f"⏰ ประกาศโดย {announcer_name} | {date_str} เวลา {time_str}"
        )

        # ถ้ามีรูปภาพ ให้แสดงในตัวการ์ด
        if รูปภาพ:
            embed.set_image(url=รูปภาพ.url)

        # ========== ส่งข้อความพร้อมแท็ก @everyone และการ์ด ==========
        await interaction.response.send_message(
            content="@everyone",
            embed=embed
        )

    except Exception as e:
        print(f"❌ Error: {e}")
        if not interaction.response.is_done():
            await interaction.response.send_message(
                f"❌ เกิดข้อผิดพลาด: {e}",
                ephemeral=True
            )

# ========== รันบอท (Auto-Restart ถ้าดับ) ==========
def run_bot():
    token = os.environ.get('DISCORD_TOKEN')
    if not token:
        print("❌ ไม่พบ DISCORD_TOKEN ใน Environment Variables")
        return

    while True:
        try:
            bot.run(token, reconnect=True)
        except Exception as e:
            print(f"❌ บอท Crash: {e}")
            print("🔄 กำลัง restart ใน 10 วินาที...")
            time.sleep(10)

if __name__ == "__main__":
    # รัน Flask ใน Thread แยก
    web_thread = threading.Thread(target=run_web)
    web_thread.daemon = True
    web_thread.start()
    
    # รันบอท
    run_bot()
