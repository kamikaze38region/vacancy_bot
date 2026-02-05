import os
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
HR_CHAT_ID = int(os.getenv("HR_CHAT_ID", "392635427"))  # твой chat_id

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is not set")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

class Form(StatesGroup):
    name = State()
    phone = State()
    vacancy = State()
    city = State()

VACANCIES = ["Повар", "Курьер", "Администратор", "Сборщик заказов"]

def kb_vacancies():
    kb = ReplyKeyboardBuilder()
    for v in VACANCIES:
        kb.add(KeyboardButton(text=v))
    kb.adjust(2)
    return kb.as_markup(resize_keyboard=True, one_time_keyboard=True)

def kb_contact():
    kb = ReplyKeyboardBuilder()
    kb.add(KeyboardButton(text="📞 Поделиться номером", request_contact=True))
    kb.add(KeyboardButton(text="Ввести номер вручную"))
    kb.adjust(1)
    return kb.as_markup(resize_keyboard=True, one_time_keyboard=True)

def kb_skip_city():
    kb = ReplyKeyboardBuilder()
    kb.add(KeyboardButton(text="Пропустить"))
    kb.adjust(1)
    return kb.as_markup(resize_keyboard=True, one_time_keyboard=True)

@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    # метка источника из /start site
    start_payload = ""
    if message.text:
        parts = message.text.split(maxsplit=1)
        if len(parts) == 2:
            start_payload = parts[1].strip()

    await state.update_data(source=("сайт" if start_payload else "telegram"))
    await message.answer(
        "Привет! 👋\n"
        "Это анкета на работу в *Пицца Роллер* 🍕\n\n"
        "Ответь на пару вопросов — и мы быстро свяжемся 🙌",
        parse_mode="Markdown"
    )
    await message.answer("Как тебя зовут?")
    await state.set_state(Form.name)

@dp.message(Form.name, F.text)
async def got_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await message.answer("Оставь номер телефона для связи:", reply_markup=kb_contact())
    await state.set_state(Form.phone)

@dp.message(Form.phone, F.contact)
async def got_phone_contact(message: Message, state: FSMContext):
    phone = message.contact.phone_number.strip()
    await state.update_data(phone=phone)
    await message.answer("Выбери вакансию:", reply_markup=kb_vacancies())
    await state.set_state(Form.vacancy)

@dp.message(Form.phone, F.text)
async def got_phone_text(message: Message, state: FSMContext):
    # если человек нажал "Ввести номер вручную" — попросим номер
    txt = message.text.strip()
    if txt.lower().startswith("ввести"):
        await message.answer("Ок, напиши номер телефона текстом (пример: +7 9XX XXX-XX-XX)")
        return

    # иначе считаем, что это номер
    await state.update_data(phone=txt)
    await message.answer("Выбери вакансию:", reply_markup=kb_vacancies())
    await state.set_state(Form.vacancy)

@dp.message(Form.vacancy, F.text)
async def got_vacancy(message: Message, state: FSMContext):
    vac = message.text.strip()
    if vac not in VACANCIES:
        await message.answer("Пожалуйста, выбери вакансию кнопкой ниже:", reply_markup=kb_vacancies())
        return

    await state.update_data(vacancy=vac)
    await message.answer("В каком городе/районе хочешь работать? (можно пропустить)", reply_markup=kb_skip_city())
    await state.set_state(Form.city)

@dp.message(Form.city, F.text)
async def got_city(message: Message, state: FSMContext):
    city = message.text.strip()
    if city.lower() == "пропустить":
        city = ""

    data = await state.get_data()

    name = data.get("name", "")
    phone = data.get("phone", "")
    vacancy = data.get("vacancy", "")
    source = data.get("source", "telegram")

    text = (
        "🍕 *Новая заявка | Пицца Роллер*\n\n"
        f"*Имя:* {name}\n"
        f"*Телефон:* {phone}\n"
        f"*Вакансия:* {vacancy}\n"
        + (f"*Город/район:* {city}\n" if city else "")
        + f"*Источник:* {source}\n"
        f"*Профиль:* @{message.from_user.username or 'без username'}\n"
        f"*User ID:* {message.from_user.id}"
    )

    await bot.send_message(HR_CHAT_ID, text, parse_mode="Markdown")
    await message.answer(
        "Спасибо! 🙌\n"
        "Заявка отправлена. Мы свяжемся с тобой в ближайшее время.",
        reply_markup=ReplyKeyboardBuilder().as_markup(resize_keyboard=True)
    )
    await state.clear()

@dp.message()
async def fallback(message: Message):
    await message.answer("Нажми /start чтобы заполнить анкету 🙂")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
