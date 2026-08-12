import discord
from discord.ext import commands
from discord import app_commands
import os
import threading
from flask import Flask

# ========== Web Server (ให้ UptimeRobot Ping) ==========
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
    # เช็คสิทธิ์ @everyone
    if not interaction.guild.me.guild_permissions.mention_everyone:
        await interaction.response.send_message(
            "❌ บอทไม่มีสิทธิ์ใช้ @everyone",
            ephemeral=True
        )
        return

    # สร้างข้อความ
    content = f"@everyone {ข้อความ}"

    # ถ้ามีลิงก์
    if ลิงก์:
        if not ลิงก์.startswith(('http://', 'https://')):
            await interaction.response.send_message(
                "⚠️ ลิงก์ไม่ถูกต้อง ต้องขึ้นต้นด้วย http:// หรือ https://",
                ephemeral=True
            )
            return
        content += f"\n\n🔗 {ลิงก์}"

    # ถ้ามีรูปภาพ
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

# ========== รันพร้อมกัน ==========
if __name__ == "__main__":
    web_thread = threading.Thread(target=run_web)
    web_thread.daemon = True
    web_thread.start()

    token = os.environ.get('DISCORD_TOKEN')
    if token:
        bot.run(token)
    else:
        print("❌ ไม่พบ DISCORD_TOKEN ใน Environment Variables")
