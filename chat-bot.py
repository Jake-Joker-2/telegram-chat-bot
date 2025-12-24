import os
import re
import asyncio
import aiohttp
import langdetect
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from dotenv import load_dotenv

# 🔹 Загружаем переменные окружения
load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")

if not TELEGRAM_TOKEN:
    raise ValueError("❌ Проверь .env — отсутствует TELEGRAM_TOKEN")

bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()

# 🔹 Храним язык пользователя
user_languages = {}

# 💬 Определение языка
def detect_language(text: str) -> str:
    try:
        lang = langdetect.detect(text).lower()
        if "en" in lang:
            return "en"
        elif "ru" in lang:
            return "ru"
        elif re.search(r"[а-яА-Я]", text):
            return "ru"
        else:
            return "en"
    except:
        return "en"

# 🧠 Общение с новым API
async def ask_new_api(prompt: str, lang: str = "ru") -> str:
    url = "http://87.251.74.27:8000/generate"
    payload = {"prompt": prompt, "lang": lang}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, timeout=60) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    answer = data.get("response", "").strip()

                    # очистка мусора
                    answer = re.sub(r"<[^>]+>", "", answer)
                    answer = re.sub(r"\[/?[A-Z]+\]", "", answer)
                    return answer if answer else "⚠️ Модель не вернула текст."
                else:
                    return f"⚠️ Ошибка {resp.status}: {await resp.text()}"
    except Exception as e:
        return f"⚠️ Ошибка при обращении к API: {e}"

# 🔹 Клавиатура выбора языка
def language_keyboard():
    kb = ReplyKeyboardBuilder()
    kb.button(text="🇷🇺 Русский")
    kb.button(text="🇬🇧 English")
    kb.adjust(2)
    return kb.as_markup(resize_keyboard=True)

# 🔹 Команда /start
@dp.message(Command("start"))
async def start(message: types.Message):
    user_languages[message.from_user.id] = "ru"  # по умолчанию русский
    await message.answer(
        "Привет! 🤖 Я GPT-бот.\n"
        "Я могу отвечать на русском 🇷🇺 или английском 🇬🇧.\n"
        "Выбери язык ниже 👇",
        reply_markup=language_keyboard()
    )

# 🔹 Переключение языка
@dp.message(F.text.in_(["🇷🇺 Русский", "🇬🇧 English"]))
async def set_language(message: types.Message):
    if "Русский" in message.text:
        user_languages[message.from_user.id] = "ru"
        await message.answer("✅ Язык переключён на русский 🇷🇺")
    else:
        user_languages[message.from_user.id] = "en"
        await message.answer("✅ Language switched to English 🇬🇧")

# 🔹 Основной чат
@dp.message(F.text)
async def chat(message: types.Message):
    user_text = message.text.strip()
    if not user_text:
        await message.answer("⚠️ Пустое сообщение, попробуй снова 🙂")
        return

    # язык — выбранный пользователем, иначе автоопределение
    lang = user_languages.get(message.from_user.id, detect_language(user_text))
    answer = await ask_new_api(user_text, lang)

    if not answer or not answer.strip():
        answer = "⚠️ Не удалось получить ответ от модели."

    try:
        await message.answer(answer)
    except Exception as e:
        print(f"❌ Ошибка при отправке: {e}")
        await message.answer("⚠️ Ошибка при отправке ответа.")

# 🚀 Запуск
async def main():
    print("✅ Бот запущен. Нажми Ctrl+C для остановки.")
    await dp.start_polling(bot, timeout=60)

if __name__ == "__main__":
    asyncio.run(main())
