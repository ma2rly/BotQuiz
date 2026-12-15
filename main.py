import requests
import asyncio
import os
import json
from quiz import get_question
from aiogram import Bot, Dispatcher, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.types import Message
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

token = os.getenv("BOT_TOKEN")
bot = Bot(token=token)
dp = Dispatcher()

#Загрузка пользовательских настроек
SETTINGS_FILE = Path(__file__).with_name("settings.json")
try:
    settings = json.loads(
        SETTINGS_FILE.read_text(encoding="utf-8")
    )
    if not isinstance(settings, dict):
        settings = {}
except (OSError, ValueError):
    settings = {}
DIFFICULTY = {
    0: "Случайная",
    1: "Легкая",
    2: "Средняя",
    3: "Сложная"
}

user_answer = {}
used_questions = {}

menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(
            text="Начать игру", callback_data="play"
        )],
        [InlineKeyboardButton(
            text="Выбрать сложность", callback_data="settings"
        )]
    ]
)

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer("Бесконечная викторина. Начинаем?",
                         reply_markup=menu)

async def send_question(callback: CallbackQuery):
    buttons = []
    user_id = callback.from_user.id
    history = used_questions[user_id]
    difficulty = settings.get(str(user_id), 0)
    # Поиск вопроса, который еще не задавался
    for attempt in range(20):
        try:
            question, answers, right_answer = await asyncio.to_thread(
                get_question, difficulty)
        except (
                requests.RequestException,
                KeyError,
                IndexError,
                ValueError,
                TypeError):
            used_questions.pop(user_id, None)
            user_answer.pop(user_id, None)

            await callback.message.answer(
                "Не удалось загрузить вопрос. Попробуй начать игру снова.",
                reply_markup=menu)
            return
        question_key = ''.join(
            char for char in question.casefold()
            if char.isalnum())
        if question_key not in history:
            history.add(question_key)
            break
    else:
        used_questions.pop(user_id, None)
        user_answer.pop(user_id, None)
        await callback.message.answer(
            "Не удалось найти новые вопросы. Игра завершена!",
            reply_markup=menu)
        return

    # Формирование кнопок с вариантами ответа
    for number, answer in enumerate(answers, start=1):
        buttons.append([
            InlineKeyboardButton(
                text=answer,
                callback_data=f"answer_{number}")])
    buttons.append([
            InlineKeyboardButton(
                text="Завершить игру",
                callback_data="stop")])
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    sent_message = await callback.message.answer(
        question, reply_markup=keyboard)
    # Сохранение правильного ответа и айди сообщения
    user_answer[user_id] = (
        right_answer,
        answers[right_answer - 1],
        sent_message.message_id)

@dp.callback_query(F.data == "play")
async def play(callback: CallbackQuery):
    user_id = callback.from_user.id
    if user_id in used_questions:
        await callback.answer("Игра уже запущена")
        return
    used_questions[user_id] = set()
    await callback.answer()
    await callback.message.answer("Игра началась!")
    await send_question(callback)

@dp.callback_query(F.data.startswith("answer_"))
async def check_answer(callback: CallbackQuery):
    saved_answer = user_answer.get(callback.from_user.id)
    selected_answer = int(callback.data.split("_")[1])
    if saved_answer is None:
        await callback.answer("Сначала начни игру")
        return
    right_answer, correct_text, message_id = saved_answer
    if callback.message.message_id != message_id:
        await callback.answer("Этот вопрос уже неактуален!")
        return
    user_answer.pop(callback.from_user.id, None)

    if right_answer == selected_answer:
        await callback.answer("Верно!")
    else:
        await callback.answer(f"Неверно! Правильный ответ: {correct_text}")

    await callback.message.edit_reply_markup(reply_markup=None)
    await send_question(callback)

@dp.callback_query(F.data == "stop")
async def stop(callback: CallbackQuery):
    user_id = callback.from_user.id
    saved_answer = user_answer.get(user_id)
    if saved_answer is None:
        await callback.answer("Нет активного вопроса")
        return
    if callback.message.message_id != saved_answer[2]:
        await callback.answer("Эта кнопка неактуальна")
        return
    user_answer.pop(user_id, None)
    used_questions.pop(user_id, None)
    await callback.answer("Игра завершена")
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        "Спасибо за игру! Сыграем ещё?",
        reply_markup=menu)

@dp.callback_query(F.data == "settings")
async def show_settings(callback: CallbackQuery):
    user_id = str(callback.from_user.id)
    difficulty = settings.get(user_id, 0)
    buttons = []
    for number, name in DIFFICULTY.items():
        buttons.append([
            InlineKeyboardButton(
                text=name,
                callback_data=f"difficulty_{number}")])
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.answer()
    await callback.message.answer(
        f"Текущая сложность: {DIFFICULTY[difficulty]}\n"
        "Выберите новую сложность:",
        reply_markup=keyboard)

# Сохранение выбранной сложности пользователя
@dp.callback_query(F.data.startswith("difficulty_"))
async def change_difficulty(callback: CallbackQuery):
    user_id = str(callback.from_user.id)
    difficulty = int(callback.data.split("_")[1])
    if difficulty not in DIFFICULTY:
        await callback.answer("Неизвестная сложность")
        return
    new_settings = settings.copy()
    new_settings[user_id] = difficulty
    try:
        SETTINGS_FILE.write_text(
            json.dumps(new_settings, indent=4),
            encoding="utf-8")
    except OSError:
        await callback.answer("Не удалось сохранить настройки")
        return
    settings[user_id] = difficulty
    await callback.answer("Настройки сохранены")
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        f"Выбрана сложность: {DIFFICULTY[difficulty]}",
        reply_markup=menu)

async def main():
    await dp.start_polling(bot)
if __name__ == "__main__":
    asyncio.run(main())
