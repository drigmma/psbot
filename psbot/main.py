import asyncio
import logging
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery
)
import json
import os
from dotenv import load_dotenv


# ─────────────────────────────────────────────
# ЗАГРУЗКА .env
# ─────────────────────────────────────────────
load_dotenv()


# ─────────────────────────────────────────────
# НАСТРОЙКИ
# ─────────────────────────────────────────────
BOT_TOKEN = os.getenv("BOT_TOKEN")

# Читаем админ IDs из переменной окружения
ADMIN_IDS_STR = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = [int(admin_id.strip()) for admin_id in ADMIN_IDS_STR.split(",") if admin_id.strip()]

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)


# ─────────────────────────────────────────────
# СОСТОЯНИЯ
# ─────────────────────────────────────────────
class Diary(StatesGroup):
    choosing_type = State()
    date = State()
    name = State()

    events = State()
    events_review = State()
    events_improvement = State()

    learned_today = State()
    learned_from_counselor = State()  # только стажер
    want_to_learn = State()

    day_rating = State()
    team_rating = State()
    partner_rating = State()
    ratings_comment = State()

    success_situation = State()
    conclusions = State()
    badges = State()

    tomorrow_goal = State()
    tomorrow_games = State()
    help_partner = State()
    improve_tomorrow = State()


# ─────────────────────────────────────────────
# ХРАНЕНИЕ
# ─────────────────────────────────────────────

DATA_FILE = "diary_entries.json"


def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ─────────────────────────────────────────────
# КЛАВИАТУРЫ
# ─────────────────────────────────────────────

def get_main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📖 Дневник вожатого")],
            [KeyboardButton(text="📝 Дневник стажера")],
            [KeyboardButton(text="📊 Просмотр записей")],
        ],
        resize_keyboard=True
    )


def get_rating_keyboard():
    buttons, row = [], []
    for i in range(1, 11):
        row.append(InlineKeyboardButton(text=str(i), callback_data=f"rating_{i}"))
        if i % 5 == 0:
            buttons.append(row)
            row = []
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ─────────────────────────────────────────────
# START
# ─────────────────────────────────────────────

@dp.message(Command("start"))
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "👋 Добро пожаловать в дневник!",
        reply_markup=get_main_keyboard()
    )


# ─────────────────────────────────────────────
# ТИП ДНЕВНИКА
# ─────────────────────────────────────────────

@dp.message(F.text.in_(["📖 Дневник вожатого", "📝 Дневник стажера"]))
async def choose_diary_type(message: Message, state: FSMContext):
    diary_type = "Вожатый" if "вожатого" in message.text else "Стажер"
    await state.update_data(diary_type=diary_type)

    await state.set_state(Diary.date)
    await message.answer("📅 Введите дату, за которую заполняете дневник:", reply_markup=ReplyKeyboardRemove())


# ─────────────────────────────────────────────
# ДАТА
# ─────────────────────────────────────────────

@dp.message(Diary.date)
async def process_date(message: Message, state: FSMContext):
    await state.update_data(date_entered=message.text)
    await state.set_state(Diary.name)
    await message.answer("👤 Введите Ваше имя:")


# ─────────────────────────────────────────────
# ОБЩИЕ ВОПРОСЫ
# ─────────────────────────────────────────────

@dp.message(Diary.name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Diary.events)
    await message.answer("🎯 Какие мероприятия и игры провели сегодня?")


@dp.message(Diary.events)
async def events(message: Message, state: FSMContext):
    await state.update_data(events=message.text)
    await state.set_state(Diary.events_review)
    await message.answer("📝 Как прошли мероприятия?")


@dp.message(Diary.events_review)
async def events_review(message: Message, state: FSMContext):
    await state.update_data(events_review=message.text)
    await state.set_state(Diary.events_improvement)
    await message.answer("💡 Что можно было улучшить?")


@dp.message(Diary.events_improvement)
async def events_improvement(message: Message, state: FSMContext):
    await state.update_data(events_improvement=message.text)
    await state.set_state(Diary.learned_today)
    await message.answer("📚 Чему ты научился сегодня?")


# ─────────────────────────────────────────────
# УНИКАЛЬНЫЙ ВОПРОС ДЛЯ СТАЖЕРА
# ─────────────────────────────────────────────

@dp.message(Diary.learned_today)
async def learned_today(message: Message, state: FSMContext):
    await state.update_data(learned_today=message.text)

    data = await state.get_data()

    if data.get("diary_type") == "Стажер":
        await state.set_state(Diary.learned_from_counselor)
        await message.answer("📘 Что ты узнал нового от своего вожатого?")
    else:
        await state.set_state(Diary.want_to_learn)
        await message.answer("🎓 Чему бы ты хотел научиться?")


@dp.message(Diary.learned_from_counselor)
async def learned_from_counselor(message: Message, state: FSMContext):
    await state.update_data(learned_from_counselor=message.text)
    await state.set_state(Diary.want_to_learn)
    await message.answer("🎓 Чему бы ты хотел научиться?")


@dp.message(Diary.want_to_learn)
async def want_to_learn(message: Message, state: FSMContext):
    await state.update_data(want_to_learn=message.text)
    await state.set_state(Diary.day_rating)
    await message.answer("⭐ Оцените день (1–10):", reply_markup=get_rating_keyboard())


# ─────────────────────────────────────────────
# ОЦЕНКИ
# ─────────────────────────────────────────────

@dp.callback_query(Diary.day_rating, F.data.startswith("rating_"))
async def rate_day(cb: CallbackQuery, state: FSMContext):
    rating = cb.data.split("_")[1]
    await state.update_data(day_rating=rating)

    await state.set_state(Diary.team_rating)
    await cb.message.edit_text(f"⭐ Оценка дня: {rating}")
    await cb.message.answer("👥 Оценка коллектива:", reply_markup=get_rating_keyboard())


@dp.callback_query(Diary.team_rating, F.data.startswith("rating_"))
async def rate_team(cb: CallbackQuery, state: FSMContext):
    rating = cb.data.split("_")[1]
    await state.update_data(team_rating=rating)

    await state.set_state(Diary.partner_rating)

    data = await state.get_data()
    question = (
        "🤝 Оцените работу других стажеров (1–10):"
        if data.get("diary_type") == "Стажер"
        else "🤝 Оцените сработанность с напарником (1–10):"
    )

    await cb.message.edit_text(f"👥 Оценка коллектива: {rating}")
    await cb.message.answer(question, reply_markup=get_rating_keyboard())


@dp.callback_query(Diary.partner_rating, F.data.startswith("rating_"))
async def rate_partner(cb: CallbackQuery, state: FSMContext):
    rating = cb.data.split("_")[1]
    await state.update_data(partner_rating=rating)

    await state.set_state(Diary.ratings_comment)
    await cb.message.edit_text(f"🤝 Оценка: {rating}")
    await cb.message.answer("💬 Комментарий к оценкам:")


# ─────────────────────────────────────────────
# ФИНАЛЬНЫЕ ВОПРОСЫ
# ─────────────────────────────────────────────

@dp.message(Diary.ratings_comment)
async def ratings_comment(message: Message, state: FSMContext):
    await state.update_data(ratings_comment=message.text)
    await state.set_state(Diary.success_situation)
    await message.answer("🌟 Опиши ситуации успеха:")


@dp.message(Diary.success_situation)
async def success(message: Message, state: FSMContext):
    await state.update_data(success_situation=message.text)
    await state.set_state(Diary.conclusions)
    await message.answer("📌 Выводы дня:")


@dp.message(Diary.conclusions)
async def conclusions(message: Message, state: FSMContext):
    await state.update_data(conclusions=message.text)
    await state.set_state(Diary.badges)
    await message.answer("🏅 Кто получил значки и ленточки?")


@dp.message(Diary.badges)
async def badges(message: Message, state: FSMContext):
    await state.update_data(badges=message.text)
    await state.set_state(Diary.tomorrow_goal)
    await message.answer("🎯 Цель на завтра:")


@dp.message(Diary.tomorrow_goal)
async def tomorrow_goal(message: Message, state: FSMContext):
    await state.update_data(tomorrow_goal=message.text)
    await state.set_state(Diary.tomorrow_games)
    await message.answer("🎮 План игр на завтра:")


@dp.message(Diary.tomorrow_games)
async def tomorrow_games(message: Message, state: FSMContext):
    await state.update_data(tomorrow_games=message.text)
    await state.set_state(Diary.help_partner)
    await message.answer("🤲 Как помочь напарнику/другим стажерам?")


@dp.message(Diary.help_partner)
async def help_partner(message: Message, state: FSMContext):
    await state.update_data(help_partner=message.text)
    await state.set_state(Diary.improve_tomorrow)
    await message.answer("✨ Что завтра можно сделать лучше?")


@dp.message(Diary.improve_tomorrow)
async def finish(message: Message, state: FSMContext):
    await state.update_data(improve_tomorrow=message.text)

    data = await state.get_data()

    entry = {
        "user_id": message.from_user.id,
        "username": message.from_user.username,
        "filled_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "data": data
    }

    all_data = load_data()
    all_data.append(entry)
    save_data(all_data)

    await state.clear()
    await message.answer("✅ Дневник сохранён!", reply_markup=get_main_keyboard())


# ─────────────────────────────────────────────
# ПРОСМОТР ЗАПИСЕЙ ДЛЯ АДМИНА
# ─────────────────────────────────────────────

@dp.message(F.text == "📊 Просмотр записей")
async def admin_view(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        return await message.answer("❌ У вас нет доступа.")

    all_data = load_data()

    counselors = [e for e in all_data if e["data"].get("diary_type") == "Вожатый"]
    trainees = [e for e in all_data if e["data"].get("diary_type") == "Стажер"]

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"📘 Вожатые ({len(counselors)})", callback_data="view_counselors")],
        [InlineKeyboardButton(text=f"📒 Стажеры ({len(trainees)})", callback_data="view_trainees")],
    ])

    await message.answer("Выберите категорию:", reply_markup=kb)


@dp.callback_query(F.data.in_(["view_counselors", "view_trainees"]))
async def choose_category(cb: CallbackQuery):
    all_data = load_data()
    diary_type = "Вожатый" if cb.data == "view_counselors" else "Стажер"

    entries = [e for e in all_data if e["data"].get("diary_type") == diary_type]

    dates = {}
    for e in entries:
        d = e["data"].get("date_entered", "Дата не указана")
        dates.setdefault(d, []).append(e)

    kb = []
    for date, items in dates.items():
        kb.append([InlineKeyboardButton(text=f"📅 {date} ({len(items)})",
                                        callback_data=f"day_{date}_{diary_type}")])

    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_admin")])

    await cb.message.edit_text("Выберите дату:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))


@dp.callback_query(F.data.startswith("day_"))
async def show_day(cb: CallbackQuery):
    _, date, diary_type = cb.data.split("_", 2)

    all_data = load_data()
    entries = [
        e for e in all_data
        if e["data"].get("diary_type") == diary_type
        and e["data"].get("date_entered") == date
    ]

    kb = []
    for i, e in enumerate(entries):
        kb.append([InlineKeyboardButton(
            text=e["data"].get("name", "Без имени"),
            callback_data=f"entry_{i}_{date}_{diary_type}"
        )])

    kb.append([InlineKeyboardButton(text="🔙 Назад", callback_data=f"view_{'counselors' if diary_type=='Вожатый' else 'trainees'}")])

    await cb.message.edit_text("Выберите запись:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))


@dp.callback_query(F.data.startswith("entry_"))
async def show_entry(cb: CallbackQuery):
    _, index, date, diary_type = cb.data.split("_", 3)
    index = int(index)

    all_data = load_data()
    entries = [
        e for e in all_data
        if e["data"].get("diary_type") == diary_type
        and e["data"].get("date_entered") == date
    ]

    entry = entries[index]
    d = entry["data"]

    text = f"""
📓 <b>Дневник {diary_type}</b>
📅 Дата: {d.get("date_entered")}
👤 Имя: {d.get("name")}

🎯 <b>Мероприятия:</b>
{d.get("events")}

📝 <b>Как прошли:</b>
{d.get("events_review")}

💡 <b>Что улучшить:</b>
{d.get("events_improvement")}

📚 <b>Чему научился:</b>
{d.get("learned_today")}
"""

    if diary_type == "Стажер":
        text += f"""
📘 <b>Новое от вожатого:</b>
{d.get("learned_from_counselor")}
"""

    text += f"""
🎓 <b>Хочу научиться:</b>
{d.get("want_to_learn")}

⭐ Оценка дня: {d.get("day_rating")}
👥 Оценка коллектива: {d.get("team_rating")}
🤝 Оценка: {d.get("partner_rating")}

💬 <b>Комментарий:</b>
{d.get("ratings_comment")}

🌟 <b>Ситуации успеха:</b>
{d.get("success_situation")}

📌 <b>Выводы:</b>
{d.get("conclusions")}

🏅 <b>Значки:</b>
{d.get("badges")}

🎯 <b>Цель завтра:</b>
{d.get("tomorrow_goal")}

🎮 <b>Игры на завтра:</b>
{d.get("tomorrow_games")}

🤲 <b>Помощь:</b>
{d.get("help_partner")}

✨ <b>Что улучшить завтра:</b>
{d.get("improve_tomorrow")}
"""

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад", callback_data=f"day_{date}_{diary_type}")]
    ])

    await cb.message.edit_text(text, parse_mode="HTML", reply_markup=kb)


@dp.callback_query(F.data == "back_admin")
async def back_admin(cb: CallbackQuery):
    await admin_view(cb.message)


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
