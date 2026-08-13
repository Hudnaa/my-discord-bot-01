import discord
from discord.ext import commands
from discord import app_commands
import os
import threading
import time
from flask import Flask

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
intents.members = True  # ต้องเปิดเพื่อดึงข้อมูลสมาชิก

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

# ============================================================
# 📢 คำสั่ง /ประกาศ
# ============================================================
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

        if ลิงก์ and not ลิงก์.startswith(('http://', 'https://')):
            await interaction.response.send_message(
                "⚠️ ลิงก์ไม่ถูกต้อง ต้องขึ้นต้นด้วย http:// หรือ https://",
                ephemeral=True
            )
            return

        if รูปภาพ and not รูปภาพ.content_type.startswith('image/'):
            await interaction.response.send_message(
                "⚠️ ไฟล์ที่แนบไม่ใช่รูปภาพ",
                ephemeral=True
            )
            return

        embed = discord.Embed(
            description=ข้อความ,
            color=0x00BFFF
        )

        if ลิงก์:
            embed.add_field(
                name="🔗 ลิงก์เพิ่มเติม",
                value=f"[คลิกที่นี่]({ลิงก์})",
                inline=False
            )

        if รูปภาพ:
            embed.set_image(url=รูปภาพ.url)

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

# ============================================================
# 🔨 คำสั่ง /ban
# ============================================================
@bot.tree.command(name="ban", description="แบนสมาชิกพร้อมเหตุผล")
@app_commands.describe(
    ผู้ใช้="สมาชิกที่ต้องการแบน",
    สาเหตุ="สาเหตุที่แบน (ไม่บังคับ)"
)
async def ban(
    interaction: discord.Interaction,
    ผู้ใช้: discord.Member,
    สาเหตุ: str = None
):
    try:
        if not interaction.user.guild_permissions.ban_members:
            await interaction.response.send_message(
                "❌ คุณไม่มีสิทธิ์แบนสมาชิก",
                ephemeral=True
            )
            return

        if not interaction.guild.me.guild_permissions.ban_members:
            await interaction.response.send_message(
                "❌ บอทไม่มีสิทธิ์แบนสมาชิก",
                ephemeral=True
            )
            return

        if ผู้ใช้.id == interaction.user.id:
            await interaction.response.send_message(
                "❌ คุณไม่สามารถแบนตัวเองได้",
                ephemeral=True
            )
            return

        if ผู้ใช้.id == bot.user.id:
            await interaction.response.send_message(
                "❌ คุณไม่สามารถแบนบอทได้",
                ephemeral=True
            )
            return

        if ผู้ใช้.top_role >= interaction.guild.me.top_role:
            await interaction.response.send_message(
                "❌ ไม่สามารถแบนสมาชิกที่มีบทบาทสูงกว่าหรือเท่ากับบอทได้",
                ephemeral=True
            )
            return

        ban_reason = สาเหตุ if สาเหตุ else "ไม่มีสาเหตุ"
        await ผู้ใช้.ban(reason=f"แบนโดย {interaction.user} | {ban_reason}")

        embed = discord.Embed(
            title="🔨 ผู้ใช้ถูกแบนแล้ว",
            color=discord.Color.red()
        )
        embed.set_thumbnail(url=ผู้ใช้.display_avatar.url)
        embed.add_field(name="👤 ผู้ถูกแบน", value=ผู้ใช้.mention, inline=False)
        embed.add_field(name="👮 ผู้แบน", value=interaction.user.mention, inline=False)
        embed.add_field(name="📝 สาเหตุ", value=ban_reason, inline=False)
        embed.timestamp = discord.utils.utcnow()

        await interaction.response.send_message(embed=embed)

    except discord.Forbidden:
        await interaction.response.send_message(
            "❌ บอทไม่ได้รับอนุญาตให้แบนสมาชิกนี้ (อาจมีบทบาทสูงกว่า)",
            ephemeral=True
        )
    except Exception as e:
        print(f"❌ Error: {e}")
        if not interaction.response.is_done():
            await interaction.response.send_message(
                f"❌ เกิดข้อผิดพลาด: {e}",
                ephemeral=True
            )

# ============================================================
# 🚀 รันบอท
# ============================================================
def run_bot():
    token = os.environ.get('DISCORD_TOKEN')
    if not token:
        print("❌ ไม่พบ DISCORD_TOKEN")
        return

    while True:
        try:
            bot.run(token, reconnect=True)
        except Exception as e:
            print(f"❌ บอท Crash: {e}")
            print("🔄 กำลัง restart ใน 10 วินาที...")
            time.sleep(10)

if __name__ == "__main__":
    web_thread = threading.Thread(target=run_web)
    web_thread.daemon = True
    web_thread.start()
    run_bot()
