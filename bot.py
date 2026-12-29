import asyncio
import difflib
import json
import logging
import os
from pathlib import Path
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.types import FSInputFile

BOT_TOKEN = os.environ["9195850373:AAHTgz6gmB1Fq2--85Qzp_ifqwI8C99H9x0"]
BASE_DIR = Path(__file__).resolve().parent
PHOTOS_DIR = BASE_DIR / "photos"
PROGRESS_FILE = BASE_DIR / "progress.json"

TASKS = [
    {"photo": "1.jpg", "answers": ["коридор", "корридор", "коридорчик", "в коридоре"]},
    {"photo": "2.jpg", "answers": ["прихожая", "веранда", "прихожка", "в прихожей", "на веранде", "вход", "тамбур"]},
    {"photo": "3.jpg", "answers": ["ванная", "ванна", "ванная комната", "в ванной", "душ", "душевая"]},
    {"photo": "4.jpg", "answers": ["комната клима", "комната клим", "у клима", "спальня клима", "к климу", "твоя комната", "клим", "клима"]},
    {"photo": "5.jpg", "answers": ["коридор", "корридор", "коридорчик", "в коридоре"]},
    {"photo": "6.jpg", "answers": ["кухня", "кухне", "на кухне", "столовая"]},
]

TARGET_SCORE = 3
FINAL_HINT = "🎉 Красавчик, Лев! Ты справился!\n\n🔑 Вот твоя подсказка: <b>иди туда где хранятся инструменты</b>."

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def load_progress() -> dict:
    if PROGRESS_FILE.exists():
        data = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
        return {int(k): v for k, v in data.items()}
    return {}


def save_progress(progress: dict) -> None:
    PROGRESS_FILE.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding="utf-8")


user_progress = load_progress()


def is_answer_correct(user_text: str, correct_answers: list[str]) -> bool:
    text = user_text.strip().lower().replace("ё", "е")
    for ans in correct_answers:
        ans_clean = ans.lower().replace("ё", "е")
        if ans_clean in text:
            return True
        if difflib.SequenceMatcher(None, text, ans_clean).ratio() >= 0.70:
            return True
        if any(difflib.SequenceMatcher(None, word, ans_clean).ratio() >= 0.75 for word in text.split()):
            return True
    return False


async def send_next_photo(message: types.Message, user_id: int) -> None:
    state = user_progress[user_id]
    if state["index"] >= len(TASKS):
        state["index"] = 0
        await message.answer("Фотографии закончились, но нужно набрать 3 верных ответа! Идём по второму кругу 🔄")
    task = TASKS[state["index"]]
    photo = FSInputFile(PHOTOS_DIR / task["photo"])
    await message.answer_photo(photo=photo)


@dp.message(CommandStart())
async def cmd_start(message: types.Message) -> None:
    user_id = message.from_user.id
    user_progress[user_id] = {"score": 0, "index": 0, "finished": False}
    save_progress(user_progress)
    await message.answer("Лев, тебе нужно написать название комнаты в которой было сделано фото.")
    await send_next_photo(message, user_id)


@dp.message(F.text)
async def check_answer(message: types.Message) -> None:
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

    if state["score"] >= TARGET_SCORE:
        state["finished"] = True
        save_progress(user_progress)
        await message.answer(FINAL_HINT, parse_mode="HTML")
        return

    state["index"] += 1
    save_progress(user_progress)
    await send_next_photo(message, user_id)


async def main() -> None:
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
