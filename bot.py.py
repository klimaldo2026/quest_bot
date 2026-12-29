import asyncio
import difflib
import logging
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.types import FSInputFile

# ВСТАВЬ СЮДА ТОКЕН ОТ @BotFather (внутри кавычек)
BOT_TOKEN = "9195850373:AAHTgz6gmB1Fq2--85Qzp_ifqwI8C99H9x0"

# Список твоих фото и всех вариантов, как Лев может их назвать
TASKS = [
    {
        "photo": "photos/1.jpg",
        "answers": ["коридор", "корридор", "коридорчик", "в коридоре"]
    },
    {
        "photo": "photos/2.jpg",
        "answers": ["прихожая", "веранда", "прихожка", "в прихожей", "на веранде", "вход", "тамбур"]
    },
    {
        "photo": "photos/3.jpg",
        "answers": ["ванная", "ванна", "ванная комната", "в ванной", "душ", "душевая"]
    },
    {
        "photo": "photos/4.jpg",
        "answers": ["комната клима", "комната клим", "у клима", "спальня клима", "к климу", "твоя комната", "клим", "клима"]
    },
    {
        "photo": "photos/5.jpg",
        "answers": ["коридор", "корридор", "коридорчик", "в коридоре"]
    },
    {
        "photo": "photos/6.jpg",
        "answers": ["кухня", "кухне", "на кухне", "столовая"]
    }
]

TARGET_SCORE = 3  # Сколько нужно угадать
FINAL_HINT = "🎉 Красавчик, Лев! Ты справился!\n\n🔑 Вот твоя подсказка: <b>иди туда где хранятся инструменты</b>."

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

user_progress = {}


def is_answer_correct(user_text: str, correct_answers: list[str]) -> bool:
    """Проверяет ответ с учетом опечаток, мелких ошибок и перефразирований."""
    text = user_text.strip().lower().replace("ё", "е")
    
    for ans in correct_answers:
        ans_clean = ans.lower().replace("ё", "е")
        # 1. Если правильное слово просто содержится в сообщении (например, "это точно кухня")
        if ans_clean in text:
            return True
        # 2. Если фраза похожа на 70% и более (прощает опечатки типа "каридор" или "ваннай")
        if difflib.SequenceMatcher(None, text, ans_clean).ratio() >= 0.70:
            return True
        # 3. Проверяем каждое отдельное слово из сообщения брата
        for word in text.split():
            if difflib.SequenceMatcher(None, word, ans_clean).ratio() >= 0.75:
                return True
    return False


async def send_next_photo(message: types.Message, user_id: int):
    state = user_progress[user_id]
    
    # Если все 6 фото кончились, а 3 очка еще не набрано — начинаем круг заново
    if state["index"] >= len(TASKS):
        state["index"] = 0
        await message.answer("Фотографии закончились, но нужно набрать 3 верных ответа! Идём по второму кругу 🔄")

    task = TASKS[state["index"]]
    photo = FSInputFile(task["photo"])
    await message.answer_photo(photo=photo)


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    user_progress[user_id] = {"score": 0, "index": 0, "finished": False}
    
    await message.answer("Лев, тебе нужно написать название комнаты в которой было сделано фото.")
    await send_next_photo(message, user_id)


@dp.message(F.text)
async def check_answer(message: types.Message):
    user_id = message.from_user.id
    
    if user_id not in user_progress:
        await message.answer("Нажми /start, чтобы начать квест!")
        return

    state = user_progress[user_id]
    
    if state["finished"]:
        await message.answer(FINAL_HINT, parse_mode="HTML")
        return

    current_task = TASKS[state["index"]]

    if is_answer_correct(message.text, current_task["answers"]):
        state["score"] += 1
        await message.answer(f"✅ Ты отгадал! У тебя {state['score']}/{TARGET_SCORE}")
    else:
        await message.answer(f"❌ Ты не отгадал. У тебя {state['score']}/{TARGET_SCORE}")

    # Если набрал 3 очка — отдаём подсказку
    if state["score"] >= TARGET_SCORE:
        state["finished"] = True
        await message.answer(FINAL_HINT, parse_mode="HTML")
        return

    # Иначе — отправляем следующее фото
    state["index"] += 1
    await send_next_photo(message, user_id)


async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())