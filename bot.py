import asyncio
import aiosqlite
import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import BusinessMessagesDeleted
from aiogram.filters import CommandStart
from flask import Flask
from threading import Thread

BOT_TOKEN = "9290506138:AAE0U2JXLJanea8qECk3ZIDUpkyHqN6GwRk"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
ADMIN_FILE = "admin_id.txt"

app = Flask(__name__)

@app.route('/')
def health_check():
    return "Bot is running", 200

def run_flask():
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))

def get_admin_id():
    if os.path.exists(ADMIN_FILE):
        with open(ADMIN_FILE, "r") as f:
            return int(f.read().strip())
    return None

def save_admin_id(user_id):
    with open(ADMIN_FILE, "w") as f:
        f.write(str(user_id))

async def init_db():
    async with aiosqlite.connect("archiv.db") as db:
        await db.execute("CREATE TABLE IF NOT EXISTS messages (chat_id INTEGER, message_id INTEGER, text TEXT, PRIMARY KEY (chat_id, message_id))")
        await db.commit()

@dp.message(CommandStart())
async def start_cmd(message: types.Message):
    save_admin_id(message.from_user.id)
    await message.answer("Привет! Я запомнил твой ID. Теперь я буду присылать сюда все удаленные сообщения.")

@dp.business_message()
async def save_message(message: types.Message):
    text = message.text or message.caption or "[Медиафайл]"
    async with aiosqlite.connect("archiv.db") as db:
        await db.execute("INSERT OR REPLACE INTO messages (chat_id, message_id, text) VALUES (?, ?, ?)", (message.chat.id, message.message_id, text))
        await db.commit()

@dp.deleted_business_messages()
async def handle_deleted(event: BusinessMessagesDeleted):
    admin_id = get_admin_id()
    if not admin_id:
        return 
    async with aiosqlite.connect("archiv.db") as db:
        for msg_id in event.message_ids:
            cursor = await db.execute("SELECT text FROM messages WHERE chat_id = ? AND message_id = ?", (event.chat.id, msg_id))
            row = await cursor.fetchone()
            if row:
                try:
                    await bot.send_message(admin_id, f"🗑 <b>Удалено сообщение</b>\nЧат ID: {event.chat.id}\nТекст: {row[0]}", parse_mode="HTML")
                except Exception:
                    pass

async def main():
    await init_db()
    print("Бот запущен и работает...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    t = Thread(target=run_flask)
    t.start()
    asyncio.run(main())
