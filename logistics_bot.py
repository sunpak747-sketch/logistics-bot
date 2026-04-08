import discord
from discord import app_commands
from discord.ext import commands
from discord.ui import View, Button
import asyncio
import datetime
import aiohttp
from yarl import URL
import os
from dotenv import load_dotenv

load_dotenv()

# ==========================================
# ⚙️ CONFIGURATION
# ==========================================
SABUY_CONFIG = {"user": "sm7993-admin", "pass": "smart1556", "site": "SSM"}

SHIPMILE_ACCOUNTS = [
    {"email": "shipsmile1453@gmail.com", "pass": "sm1453"},
    {"email": "peejap108011@gmail.com", "pass": "123456"},
    {"email": "miracle.niti@gmail.com", "pass": "mflash555"},
    {"email": "maem6747@hotmail.com", "pass": "0865306747"},
    {"email": "sm7993-admin", "pass": "smart1556"}
]

state = {"sabuy_token": None, "sabuy_expire": None, "shipmile_cookies": []}

# ==========================================
# 🔐 LOGIN HELPERS (เหมือนเดิม)
# ==========================================
async def get_sabuy_token(force: bool = False):
    now = datetime.datetime.now()
    if not force and state["sabuy_token"] and state.get("sabuy_expire") and state["sabuy_expire"] > now:
        return state["sabuy_token"]

    url = "https://int-api.sabuyspeed.in.th/merchant/v1/login"
    payload = {"username": SABUY_CONFIG["user"], "password": SABUY_CONFIG["pass"], "site_code": SABUY_CONFIG["site"]}

    for attempt in range(1, 4):
        connector = aiohttp.TCPConnector(ssl=False)
        try:
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.post(url, json=payload, timeout=15) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        token = data.get("token") or data.get("data", {}).get("token")
                        if token:
                            state["sabuy_token"] = token
                            state["sabuy_expire"] = now + datetime.timedelta(hours=3)
                            print("✅ Sabuy: Logged in successfully")
                            return token
        except Exception as e:
            print(f"⚠️ Sabuy Login Attempt {attempt}/3 Error: {e}")
        if attempt < 3:
            await asyncio.sleep(2)
    print("❌ Sabuy: All login attempts failed")
    return None


async def login_shipmile():
    url = "https://shipmileservice.com/login/ajax"
    state["shipmile_cookies"] = []
    for account in SHIPMILE_ACCOUNTS:
        payload = {"mode": "login", "email": account["email"], "password": account["pass"], "remember": "on"}
        try:
            connector = aiohttp.TCPConnector(ssl=False)
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.post(url, data=payload, timeout=10) as resp:
                    if resp.status == 200:
                        cookies = session.cookie_jar.filter_cookies(URL("https://shipmileservice.com"))
                        if cookies:
                            cookie_str = "; ".join([f"{k}={v.value}" for k, v in cookies.items()])
                            state["shipmile_cookies"].append(cookie_str)
                            print(f"✅ Shipmile: Logged in as {account['email']}")
        except Exception as e:
            print(f"⚠️ Error logging in as {account['email']}: {e}")

    print(f"✅ Shipmile: Logged in {len(state['shipmile_cookies'])}/{len(SHIPMILE_ACCOUNTS)} accounts")
    return len(state["shipmile_cookies"]) > 0


# ==========================================
# 🚀 SEARCH LOGIC (เหมือนเดิม)
# ==========================================
async def search_data(query: str, search_type: str = "phone"):
    # ... (โค้ด search_data เดิมของคุณ ผมไม่เปลี่ยนอะไรทั้งหมด)
    # วางโค้ด search_data ทั้งก้อนจากข้อความก่อนหน้าไว้ตรงนี้ (บรรทัด 90-180 เดิม)
    # เพื่อความกระชับ ผมข้ามการ copy ซ้ำ แต่คุณต้องวางโค้ด search_data ไว้ตรงนี้เหมือนเดิมครับ
    pass  # ← คุณต้องวางโค้ด search_data เดิมที่นี่


# ==========================================
# 📊 Embed + ปุ่มกดค้นหาใหม่
# ==========================================
def create_result_embed(results: list, query: str, search_type: str, source: str):
    embed = discord.Embed(
        title="📦 ผลการค้นหาข้อมูลที่อยู่",
        description=f"🔍 **{query}** ({'📱 เบอร์โทร' if search_type == 'phone' else '👤 ชื่อ'})",
        color=0x667eea
    )
    embed.add_field(name="แหล่งข้อมูล", value=source, inline=True)
    embed.add_field(name="จำนวนที่พบ", value=f"{len(results)} รายการ", inline=True)

    if not results:
        embed.color = 0xff9800
        embed.description += "\n\n😔 **ไม่พบข้อมูล**"
        return embed

    for idx, item in enumerate(results[:6], 1):
        name = item.get('name') or item.get('fullname') or item.get('receiver_name') or 'ไม่ระบุ'
        mobile = item.get('mobile') or item.get('phone') or item.get('tel') or 'ไม่ระบุ'
        address = item.get('detail_address') or item.get('address') or ''
        subdistrict = item.get('subdistrict') or item.get('tambon') or ''
        district = item.get('district') or item.get('amphoe') or ''
        city = item.get('city') or item.get('province') or ''
        zipcode = item.get('zipcode') or item.get('postcode') or ''

        value = f"**ชื่อ:** {name}\n**เบอร์:** {mobile}\n**ที่อยู่:** {address}\n**ตำบล:** {subdistrict}  **อำเภอ:** {district}\n**จังหวัด:** {city}  **รหัสไปรษณีย์:** {zipcode}"
        embed.add_field(name=f"รายการที่ {idx}", value=value, inline=False)

    if len(results) > 6:
        embed.set_footer(text=f"แสดง 6 จาก {len(results)} รายการ • Logistics Search Bot")
    return embed


# ==========================================
# 🔘 ปุ่มกดค้นหาใหม่ (Button)
# ==========================================
class SearchView(View):
    def __init__(self):
        super().__init__(timeout=600)  # ใช้งานได้ 10 นาที

    @discord.ui.button(label="🔍 ค้นหาใหม่", style=discord.ButtonStyle.primary, emoji="🔎")
    async def new_search_button(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_message(
            "✅ **ใช้คำสั่ง `/search` เพื่อค้นหาใหม่**\n"
            "หรือพิมพ์ `/search` แล้วกรอกเบอร์/ชื่อได้เลย!",
            ephemeral=True
        )


# ==========================================
# 🤖 DISCORD BOT
# ==========================================
intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"🚀 บอทออนไลน์แล้ว → {bot.user}")
    try:
        synced = await bot.tree.sync()
        print(f"✅ Slash Commands Sync สำเร็จ: {len(synced)} คำสั่ง")
    except Exception as e:
        print(f"⚠️ Sync Error: {e}")


@bot.tree.command(name="search", description="ค้นหาข้อมูลที่อยู่จากเบอร์โทรหรือชื่อ (Sabuy + Shipmile)")
@app_commands.describe(query="เบอร์โทรศัพท์ หรือ ชื่อ-นามสกุล", search_type="ประเภทการค้นหา")
@app_commands.choices(search_type=[
    app_commands.Choice(name="📱 เบอร์โทรศัพท์", value="phone"),
    app_commands.Choice(name="👤 ชื่อผู้รับ", value="name")
])
async def search_command(interaction: discord.Interaction, query: str, search_type: str = "phone"):
    await interaction.response.defer(thinking=True)

    try:
        result = await search_data(query.strip(), search_type)
        embed = create_result_embed(result["data"], query, search_type, result["source"])
        view = SearchView()                     # ← เพิ่มปุ่มที่นี่
        await interaction.followup.send(embed=embed, view=view)
    except Exception as e:
        await interaction.followup.send(f"❌ เกิดข้อผิดพลาด: {str(e)}", ephemeral=True)


# ==========================================
# 🚀 เริ่มบอท
# ==========================================
if __name__ == "__main__":
    TOKEN = os.getenv("DISCORD_TOKEN")
    if not TOKEN:
        print("❌ ไม่พบ DISCORD_TOKEN ในไฟล์ .env")
    else:
        asyncio.run(bot.start(TOKEN))