from pyrogram import Client, filters, StopPropagation
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.enums import ButtonStyle
from motor.motor_asyncio import AsyncIOMotorClient
from config import ADMIN, LOG_CHANNEL, DB_URI, DB_NAME, AUTH_CHANNELS, AUTH_REQ_CHANNELS

def normalize_ids(*items):
    ids = set()
    for item in items:
        if item is None:
            continue
        if isinstance(item, (list, tuple, set)):
            ids.update(item)
        else:
            ids.add(item)
    return ids

BYPASS_IDS = normalize_ids(ADMIN, LOG_CHANNEL, AUTH_CHANNELS, AUTH_REQ_CHANNELS)

class TechifyBots:
    def __init__(self):
        mongo_client = AsyncIOMotorClient(DB_URI)
        db = mongo_client[DB_NAME]
        self.settings_col = db["settings"]

    async def get_maintenance(self) -> bool:
        data = await self.settings_col.find_one({"_id": "maintenance"})
        return data.get("status", False) if data else False

    async def set_maintenance(self, status: bool):
        await self.settings_col.update_one(
            {"_id": "maintenance"},
            {"$set": {"status": status}},
            upsert=True
        )

tb = TechifyBots()

@Client.on_message(~filters.bot & ~filters.service & ~filters.me, group=-1)
async def maintenance_blocker(client: Client, m: Message):
    if not await tb.get_maintenance():
        return
    if (m.from_user and m.from_user.id in BYPASS_IDS) or m.chat.id in BYPASS_IDS:
        return
    try:
        await m.delete()
    except:
        pass
    try:
        await client.send_message(
            m.chat.id,
            (
                "<blockquote>⚠️ 𝗠𝗮𝗶𝗻𝘁𝗲𝗻𝗮𝗻𝗰𝗲 𝗠𝗼𝗱𝗲</blockquote>\n\n"
                f"{m.from_user.mention if m.from_user else ''}, "
                "𝖳𝗁𝗂𝗌 𝖻𝗈𝗍 𝗂𝗌 𝗍𝖾𝗆𝗉𝗈𝗋𝖺𝗋𝗂𝗅𝗒 𝗎𝗇𝖺𝗏𝖺𝗂𝗅𝖺𝖻𝗅𝖾 𝖽𝗎𝖾 𝗍𝗈 𝗌𝖼𝗁𝖾𝖽𝗎𝗅𝖾𝖽 𝗆𝖺𝗂𝗇𝗍𝖾𝗇𝖺𝗇𝖼𝖾.\n\n"
                "𝖯𝗅𝖾𝖺𝗌𝖾 𝗍𝗋𝗒 𝖺𝗀𝖺𝗂𝗇 𝗅𝖺𝗍𝖾𝗋 𝗈𝗋 𝖼𝗈𝗇𝗍𝖺𝖼𝗍 𝗍𝗁𝖾 𝗈𝗐𝗇𝖾𝗋 𝖿𝗈𝗋 𝗆𝗈𝗋𝖾 𝗂𝗇𝖿𝗈𝗋𝗆𝖺𝗍𝗂𝗈𝗇."
            ),
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("👨‍💻 𝖮𝗐𝗇𝖾𝗋", user_id=int(ADMIN), style=ButtonStyle.PRIMARY)
            ]])
        )
    except:
        pass
    raise StopPropagation

@Client.on_message(filters.command("maintenance") & filters.private & filters.user(ADMIN))
async def maintenance_cmd(_, m: Message):
    args = m.text.split(maxsplit=1)
    if len(args) < 2:
        return await m.reply("𝖴𝗌𝖺𝗀𝖾: <code>/maintenance on</code> 𝗈𝗋 <code>/maintenance off</code>")
    status = args[1].lower()
    if status == "on":
        if await tb.get_maintenance():
            return await m.reply("⚠️ 𝖬𝖺𝗂𝗇𝗍𝖾𝗇𝖺𝗇𝖼𝖾 𝗆𝗈𝖽𝖾 𝗂𝗌 𝖺𝗅𝗋𝖾𝖺𝖽𝗒 𝖾𝗇𝖺𝖻𝗅𝖾𝖽.")
        await tb.set_maintenance(True)
        return await m.reply("✅ 𝖬𝖺𝗂𝗇𝗍𝖾𝗇𝖺𝗇𝖼𝖾 𝗆𝗈𝖽𝖾 𝖾𝗇𝖺𝖻𝗅𝖾𝖽.")
    if status == "off":
        if not await tb.get_maintenance():
            return await m.reply("⚠️ 𝖬𝖺𝗂𝗇𝗍𝖾𝗇𝖺𝗇𝖼𝖾 𝗆𝗈𝖽𝖾 𝗂𝗌 𝖺𝗅𝗋𝖾𝖺𝖽𝗒 𝖽𝗂𝗌𝖺𝖻𝗅𝖾𝖽.")
        await tb.set_maintenance(False)
        return await m.reply("✅ 𝖬𝖺𝗂𝗇𝗍𝖾𝗇𝖺𝗇𝖼𝖾 𝗆𝗈𝖽𝖾 𝖽𝗂𝗌𝖺𝖻𝗅𝖾𝖽.")
    await m.reply("❌ 𝖨𝗇𝗏𝖺𝗅𝗂𝖽 𝗌𝗍𝖺𝗍𝗎𝗌. 𝖴𝗌𝖾 <code>on</code> 𝗈𝗋 <code>off</code>.")