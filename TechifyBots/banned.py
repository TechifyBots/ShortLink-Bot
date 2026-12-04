from pyrogram import Client, filters, StopPropagation
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.enums import ButtonStyle
from motor.motor_asyncio import AsyncIOMotorClient
from config import ADMIN, DB_URI, DB_NAME

BAN_TEXT = "🚫 𝖸𝗈𝗎 𝖺𝗋𝖾 𝖻𝖺𝗇𝗇𝖾𝖽 𝖿𝗋𝗈𝗆 𝗎𝗌𝗂𝗇𝗀 𝗍𝗁𝗂𝗌 𝖻𝗈𝗍."

# ================= DATABASE ================= #

class TechifyBots:
    def __init__(self):
        mongo_client = AsyncIOMotorClient(DB_URI)
        db = mongo_client[DB_NAME]
        self.banned_users = db["banned_users"]
        self.banned_channels = db["banned_channels"]

    async def ban(self, target_id: int, reason: str = None) -> bool:
        try:
            col = self.banned_users if target_id > 0 else self.banned_channels
            await col.update_one({"id": target_id}, {"$set": {"reason": reason}}, upsert=True)
            return True
        except:
            return False

    async def unban(self, target_id: int) -> bool:
        try:
            col = self.banned_users if target_id > 0 else self.banned_channels
            return (await col.delete_one({"id": target_id})).deleted_count > 0
        except:
            return False

    async def is_banned(self, target_id: int):
        col = self.banned_users if target_id > 0 else self.banned_channels
        return await col.find_one({"id": target_id})

tb = TechifyBots()

# ================= GLOBAL SEND GUARD ================= #

_original_send_message = Client.send_message
_original_send_document = Client.send_document
_original_send_video = Client.send_video
_original_send_sticker = Client.send_sticker
_original_send_photo = Client.send_photo
_original_send_audio = Client.send_audio
_original_send_animation = Client.send_animation

async def _guard_send(client, chat_id: int):
    if await tb.is_banned(chat_id):
        try:
            await _original_send_message(client, chat_id, BAN_TEXT,
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("👨‍💻 𝖮𝗐𝗇𝖾𝗋 👨‍💻", user_id=int(ADMIN), style=ButtonStyle.PRIMARY)]])
            )
        except:
            pass
        return False
    return True

async def send_message(self, chat_id, *a, **kw):
    if not await _guard_send(self, chat_id):
        return
    return await _original_send_message(self, chat_id, *a, **kw)

async def send_document(self, chat_id, *a, **kw):
    if not await _guard_send(self, chat_id):
        return
    return await _original_send_document(self, chat_id, *a, **kw)

async def send_video(self, chat_id, *a, **kw):
    if not await _guard_send(self, chat_id):
        return
    return await _original_send_video(self, chat_id, *a, **kw)

async def send_sticker(self, chat_id, *a, **kw):
    if not await _guard_send(self, chat_id):
        return
    return await _original_send_sticker(self, chat_id, *a, **kw)

async def send_photo(self, chat_id, *a, **kw):
    if not await _guard_send(self, chat_id):
        return
    return await _original_send_photo(self, chat_id, *a, **kw)

async def send_audio(self, chat_id, *a, **kw):
    if not await _guard_send(self, chat_id):
        return
    return await _original_send_audio(self, chat_id, *a, **kw)

async def send_animation(self, chat_id, *a, **kw):
    if not await _guard_send(self, chat_id):
        return
    return await _original_send_animation(self, chat_id, *a, **kw)

Client.send_message = send_message
Client.send_document = send_document
Client.send_video = send_video
Client.send_sticker = send_sticker
Client.send_photo = send_photo
Client.send_audio = send_audio
Client.send_animation = send_animation

# ================= INCOMING BAN CHECK ================= #

@Client.on_message(~filters.user(ADMIN) & ~filters.bot & ~filters.service, group=-2)
async def global_ban_checker(client: Client, m: Message):
    ban = None
    if m.from_user:
        ban = await tb.is_banned(m.from_user.id)
    if not ban and m.chat and m.chat.id < 0:
        ban = await tb.is_banned(m.chat.id)
    if not ban:
        return
    try:
        await m.delete()
    except:
        pass
    text = BAN_TEXT + (f"\n\n𝖱𝖾𝖺𝗌𝗈𝗇: {ban['reason']}" if ban.get("reason") else "")
    try:
        await client.send_message(
            m.chat.id,
            text,
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("👨‍💻 𝖮𝗐𝗇𝖾𝗋 👨‍💻", user_id=int(ADMIN), style=ButtonStyle.PRIMARY)]]
            )
        )
    except:
        pass
    raise StopPropagation

# ================= ADMIN COMMANDS ================= #

@Client.on_message(filters.command("ban") & filters.private & filters.user(ADMIN))
async def ban_cmd(c: Client, m: Message):
    parts = m.text.split(maxsplit=2)
    if len(parts) < 2:
        return await m.reply("𝖴𝗌𝖺𝗀𝖾: /ban user_id or channel_id [reason]")
    try:
        target_id = int(parts[1])
    except:
        return await m.reply("𝖨𝗇𝗏𝖺𝗅𝗂𝖽 𝖨𝖣")
    reason = parts[2] if len(parts) > 2 else None
    await tb.ban(target_id, reason)
    await m.reply(f"✅ `{target_id}` 𝖻𝖺𝗇𝗇𝖾𝖽.")
    try:
        await c.send_message(target_id, BAN_TEXT + (f"\n\n𝖱𝖾𝖺𝗌𝗈𝗇: {reason}" if reason else ""))
    except:
        pass

@Client.on_message(filters.command("unban") & filters.private & filters.user(ADMIN))
async def unban_cmd(c: Client, m: Message):
    parts = m.text.split(maxsplit=1)
    if len(parts) < 2:
        return await m.reply("𝖴𝗌𝖺𝗀𝖾: /unban user_id or channel_id")
    try:
        target_id = int(parts[1])
    except:
        return await m.reply("𝖨𝗇𝗏𝖺𝗅𝗂𝖽 𝖨𝖣.")
    if await tb.unban(target_id):
        await m.reply(f"✅ `{target_id}` 𝗎𝗇𝖻𝖺𝗇𝗇𝖾𝖽.")
        try:
            await c.send_message(target_id, "✅ 𝖸𝗈𝗎 𝗁𝖺𝗏𝖾 𝖻𝖾𝖾𝗇 𝗎𝗇𝖻𝖺𝗇𝗇𝖾𝖽.")
        except:
            pass
    else:
        await m.reply("❌ 𝖨𝖣 𝗐𝖺𝗌 𝗇𝗈𝗍 𝖻𝖺𝗇𝗇𝖾𝖽.")

@Client.on_message(filters.command("banned") & filters.private & filters.user(ADMIN))
async def banned_cmd(client: Client, m: Message):
    users = await tb.banned_users.find().to_list(None)
    channels = await tb.banned_channels.find().to_list(None)
    if not users and not channels:
        return await m.reply("𝖭𝗈 𝗎𝗌𝖾𝗋𝗌 𝗈𝗋 𝖼𝗁𝖺𝗇𝗇𝖾𝗅𝗌 𝖺𝗋𝖾 𝖼𝗎𝗋𝗋𝖾𝗇𝗍𝗅𝗒 𝖻𝖺𝗇𝗇𝖾𝖽.")
    text = "🚫 𝖡𝖺𝗇𝗇𝖾𝖽 𝖫𝗂𝗌𝗍:\n\n"
    for u in users:
        text += f"{u['id']} — {u.get('reason','𝖭𝗈 𝗋𝖾𝖺𝗌𝗈𝗇')}\n"
    for c in channels:
        text += f"{c['id']} — {c.get('reason','𝖭𝗈 𝗋𝖾𝖺𝗌𝗈𝗇')}\n"
    if len(text) <= 4000:
        return await m.reply(text)
    await client.send_document(m.chat.id, text.encode(), file_name="banned_list.txt")