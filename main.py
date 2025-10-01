from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton, \
    ReplyKeyboardRemove
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile
import asyncio
import logging

import config
from admin import admin_router  # Импортируем роутер админки
from db import db  # Импортируем базу данных

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация бота и диспетчера
bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()

# Подключаем роутер админки
dp.include_router(admin_router)


class UserStates(StatesGroup):
    waiting_for_action = State()
    module_selection = State()
    pose_selection = State()
    waiting_for_section = State()


# Функция для отправки фото модуля
async def send_module_photo(module_name, message):
    photo_mapping = {
        "2": "Photo1/асаны 2 модуля.jpg",
        "3": "Photo1/асаны 3 модуля.jpg",
        "4": "Photo1/асаны 4 модуля.jpg",
        "5": "Photo1/асаны 5 модуля.jpg",
        "6": "Photo1/асаны 6 модуля.jpg",
        "7-8": "Photo1/асаны 7-8 модуля.jpg"
    }

    photo_path = photo_mapping.get(module_name)
    if photo_path:
        try:
            photo = FSInputFile(photo_path)
            await message.answer_photo(photo)
        except Exception as e:
            logger.error(f"Не удалось отправить фото для модуля {module_name}: {e}")
    else:
        logger.error(f"Фото для модуля {module_name} не найдено")


# Функция для создания клавиатуры с асанами
def create_poses_keyboard(module_name, start, end, rows_config):
    keyboard = InlineKeyboardBuilder()

    # Добавляем кнопки с номерами асан
    for i in range(start, end + 1):
        keyboard.button(text=str(i), callback_data=f"pose_{i}")

    # Распределяем кнопки по рядам согласно конфигурации
    keyboard.adjust(*rows_config)

    # Добавляем кнопку возврата к выбору модуля
    keyboard.row(InlineKeyboardButton(text="⬅️ Выбор другого модуля", callback_data="back_to_modules"))

    return keyboard


# Функция для создания клавиатуры со всеми асанами (1-73)
def create_all_poses_keyboard():
    keyboard = InlineKeyboardBuilder()

    # Добавляем кнопки с номерами асан от 1 до 73
    for i in range(1, 74):
        keyboard.button(text=str(i), callback_data=f"pose_{i}")

    # Распределяем по 8 кнопок в ряду (получится 10 рядов)
    keyboard.adjust(8, 8, 8, 8, 8, 8, 8, 8, 8, 3)

    # Добавляем кнопку возврата к выбору модуля
    keyboard.row(InlineKeyboardButton(text="⬅️ Выбор модуля", callback_data="back_to_modules"))

    return keyboard


# Функция для создания меню с разделами асаны
def create_sections_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="‼️ • Ограничения •"),
                KeyboardButton(text="🧱 • Подводящие •")
            ],
            [
                KeyboardButton(text="🏠 • Отстройка •"),
                KeyboardButton(text="🌱 • Упрощения •")
            ],
            [
                KeyboardButton(text="🦾 • Биомеханика •"),
                KeyboardButton(text="🤕 • Травмы •")
            ],
            [
                KeyboardButton(text="🪬 • Правки •"),
                KeyboardButton(text="🍊 • Польза •")
            ],
            [
                KeyboardButton(text="🌳 • Усложнения •"),
                KeyboardButton(text="⬅️ Назад")  # Изменено с "⬅️ Назад к выбору асаны"
            ]
        ],
        resize_keyboard=True
    )


# Обработчик команды /start
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    keyboard = InlineKeyboardBuilder()
    keyboard.button(text="📖 Приступить", callback_data="begin")

    welcome_text = """Добро пожаловать, на путь познания йоги 🙏🏻 
Эта методичка, пригодится вам, на этом пути , будь вы начинающий, практикующий или опытный йог. 
Выберете необходимый номер в каталоге  и с легкостью идите по этому пути. 
«Йога-это свет ✨ однажды зажженный он никогда не погаснет». БКС Айенгар"""


    # Отправляем только текст без фото
    await message.answer(
        welcome_text,
        reply_markup=keyboard.as_markup(),
        parse_mode=ParseMode.MARKDOWN
    )

    await state.set_state(UserStates.waiting_for_action)


# Обработчик нажатия на кнопку "Приступить"
@dp.callback_query(lambda c: c.data == "begin")
async def process_begin(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()

    # Создаем клавиатуру с модулями (без модуля 1)
    keyboard = InlineKeyboardBuilder()

    # Первый ряд: модули 2, 3, 4
    keyboard.row(
        InlineKeyboardButton(text="2", callback_data="module_2"),
        InlineKeyboardButton(text="3", callback_data="module_3"),
        InlineKeyboardButton(text="4", callback_data="module_4")
    )
    # Второй ряд: модули 5, 6, 7-8
    keyboard.row(
        InlineKeyboardButton(text="5", callback_data="module_5"),
        InlineKeyboardButton(text="6", callback_data="module_6"),
        InlineKeyboardButton(text="7-8", callback_data="module_7_8")
    )
    # Третий ряд: кнопка "ввод номера асаны" (большая, на весь ряд)
    keyboard.row(InlineKeyboardButton(text="🔢 Ввод номера асаны", callback_data="input_pose"))

    # Отправляем фото списка асан
    try:
        photo = FSInputFile("Photo1/Список асан методички.jpg")
        await callback_query.message.answer_photo(
            photo,
            caption="Выберите модуль⬇️",
            reply_markup=keyboard.as_markup()
        )
    except Exception as e:
        logger.error(f"Не удалось отправить фото списка асан: {e}")
        # Если фото не отправилось, отправляем текст с клавиатурой
        await callback_query.message.answer(
            "Выберите модуль⬇️",
            reply_markup=keyboard.as_markup()
        )

    await state.set_state(UserStates.module_selection)


# Обработчики выбора модуля
@dp.callback_query(lambda c: c.data == "module_2")
async def process_module_2(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.update_data(selected_module="2")

    # Отправляем фото модуля
    await send_module_photo("2", callback_query.message)

    keyboard = create_poses_keyboard("2", 1, 13, [7, 6])
    await callback_query.message.answer("Выберите номер асаны ⬇️", reply_markup=keyboard.as_markup())
    await state.set_state(UserStates.pose_selection)


@dp.callback_query(lambda c: c.data == "module_3")
async def process_module_3(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.update_data(selected_module="3")

    # Отправляем фото модуля
    await send_module_photo("3", callback_query.message)

    keyboard = create_poses_keyboard("3", 14, 24, [6, 5])
    await callback_query.message.answer("Выберите номер асаны ⬇️", reply_markup=keyboard.as_markup())
    await state.set_state(UserStates.pose_selection)


@dp.callback_query(lambda c: c.data == "module_4")
async def process_module_4(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.update_data(selected_module="4")

    # Отправляем фото модуля
    await send_module_photo("4", callback_query.message)

    keyboard = create_poses_keyboard("4", 25, 39, [5, 5, 5])
    await callback_query.message.answer("Выберите номер асаны ⬇️", reply_markup=keyboard.as_markup())
    await state.set_state(UserStates.pose_selection)


@dp.callback_query(lambda c: c.data == "module_5")
async def process_module_5(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.update_data(selected_module="5")

    # Отправляем фото модуля
    await send_module_photo("5", callback_query.message)

    keyboard = create_poses_keyboard("5", 40, 52, [5, 5, 3])
    await callback_query.message.answer("Выберите номер асаны ⬇️", reply_markup=keyboard.as_markup())
    await state.set_state(UserStates.pose_selection)


@dp.callback_query(lambda c: c.data == "module_6")
async def process_module_6(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.update_data(selected_module="6")

    # Отправляем фото модуля
    await send_module_photo("6", callback_query.message)

    keyboard = create_poses_keyboard("6", 53, 66, [5, 5, 4])
    await callback_query.message.answer("Выберите номер асаны ⬇️", reply_markup=keyboard.as_markup())
    await state.set_state(UserStates.pose_selection)


@dp.callback_query(lambda c: c.data == "module_7_8")
async def process_module_7_8(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()
    await state.update_data(selected_module="7-8")

    # Отправляем фото модуля
    await send_module_photo("7-8", callback_query.message)

    keyboard = create_poses_keyboard("7-8", 67, 73, [3, 3, 1])
    await callback_query.message.answer("Выберите номер асаны ⬇️", reply_markup=keyboard.as_markup())
    await state.set_state(UserStates.pose_selection)


# Обработчик выбора асаны
@dp.callback_query(lambda c: c.data.startswith("pose_"))
async def process_pose(callback_query: types.CallbackQuery, state: FSMContext):
    pose_number = int(callback_query.data.split("_")[1])
    await callback_query.answer()

    # Получаем информацию об асане из базы данных
    pose_info = db.get_pose(pose_number)

    if not pose_info:
        await callback_query.message.answer(f"❌ Асана {pose_number} не найдена в базе данных.")
        return

    # Формируем сообщение с информацией об асане
    message_text = f"<b>Асана {pose_number}</b>\n\n"
    message_text += f"{pose_info['description']}\n\n"
    message_text += f"<b>Модуль:</b> {pose_info['module']}"

    # Если есть фото, отправляем его с текстом
    if pose_info.get('photo_file_id'):
        pose_message = await callback_query.message.answer_photo(
            pose_info['photo_file_id'],
            caption=message_text,
            parse_mode=ParseMode.HTML
        )
    else:
        pose_message = await callback_query.message.answer(message_text, parse_mode=ParseMode.HTML)

    # Сохраняем ID сообщения с асаной для последующего удаления
    await state.update_data(
        current_pose=pose_number,
        pose_message_id=pose_message.message_id,
        last_section_message_id=None
    )

    # Отправляем меню с разделами
    sections_message = await callback_query.message.answer(
        "Выберите раздел для подробной информации:",
        reply_markup=create_sections_menu()
    )

    await state.update_data(sections_message_id=sections_message.message_id)
    await state.set_state(UserStates.waiting_for_section)


# Обработчик кнопки ввода номера асаны
@dp.callback_query(lambda c: c.data == "input_pose")
async def process_input_pose(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()

    # Создаем клавиатуру со всеми асанами (1-73)
    keyboard = create_all_poses_keyboard()

    await callback_query.message.answer(
        "Выберите номер асаны (1-73) ⬇️",
        reply_markup=keyboard.as_markup()
    )
    await state.set_state(UserStates.pose_selection)


# Обработчик кнопки возврата к выбору модуля
@dp.callback_query(lambda c: c.data == "back_to_modules")
async def process_back_to_modules(callback_query: types.CallbackQuery, state: FSMContext):
    await callback_query.answer()

    # Создаем клавиатуру с модулями (без модуля 1)
    keyboard = InlineKeyboardBuilder()

    # Первый ряд: модули 2, 3, 4
    keyboard.row(
        InlineKeyboardButton(text="2", callback_data="module_2"),
        InlineKeyboardButton(text="3", callback_data="module_3"),
        InlineKeyboardButton(text="4", callback_data="module_4")
    )
    # Второй ряд: модули 5, 6, 7-8
    keyboard.row(
        InlineKeyboardButton(text="5", callback_data="module_5"),
        InlineKeyboardButton(text="6", callback_data="module_6"),
        InlineKeyboardButton(text="7-8", callback_data="module_7_8")
    )
    # Третий ряд: кнопка "ввод номера асаны" (большая, на весь ряд)
    keyboard.row(InlineKeyboardButton(text="🔢 Ввод номера асаны", callback_data="input_pose"))

    # Отправляем фото списка асан при возврате к выбору модуля
    try:
        photo = FSInputFile("Photo1/Список асан методички.jpg")
        await callback_query.message.answer_photo(
            photo,
            caption="Выберите модуль⬇️",
            reply_markup=keyboard.as_markup()
        )
    except Exception as e:
        logger.error(f"Не удалось отправить фото списка асан: {e}")
        # Если фото не отправилось, отправляем текст с клавиатурой
        await callback_query.message.answer(
            "Выберите модуль⬇️",
            reply_markup=keyboard.as_markup()
        )

    await state.set_state(UserStates.module_selection)


# Обработчик возврата к выбору асаны из меню разделов
@dp.message(lambda message: message.text == "⬅️ Назад", StateFilter(UserStates.waiting_for_section))
async def process_back_to_pose_selection(message: types.Message, state: FSMContext):
    # Получаем данные из состояния
    data = await state.get_data()

    # Удаляем меню разделов
    await message.answer("Меню скрыто", reply_markup=ReplyKeyboardRemove())

    # Удаляем последнее сообщение с разделом, если оно есть
    last_section_message_id = data.get('last_section_message_id')
    if last_section_message_id:
        try:
            await bot.delete_message(message.chat.id, last_section_message_id)
        except Exception as e:
            logger.error(f"Не удалось удалить сообщение: {e}")

    # Удаляем сообщение с меню разделов
    sections_message_id = data.get('sections_message_id')
    if sections_message_id:
        try:
            await bot.delete_message(message.chat.id, sections_message_id)
        except Exception as e:
            logger.error(f"Не удалось удалить сообщение меню: {e}")

    # Получаем выбранный модуль из состояния
    selected_module = data.get('selected_module')

    # Создаем соответствующую клавиатуру в зависимости от модуля
    if selected_module == "2":
        keyboard = create_poses_keyboard("2", 1, 13, [7, 6])
    elif selected_module == "3":
        keyboard = create_poses_keyboard("3", 14, 24, [6, 5])
    elif selected_module == "4":
        keyboard = create_poses_keyboard("4", 25, 39, [5, 5, 5])
    elif selected_module == "5":
        keyboard = create_poses_keyboard("5", 40, 52, [5, 5, 3])
    elif selected_module == "6":
        keyboard = create_poses_keyboard("6", 53, 66, [5, 5, 4])
    elif selected_module == "7-8":
        keyboard = create_poses_keyboard("7-8", 67, 73, [3, 3, 1])
    else:
        # Если модуль не найден, возвращаем к выбору модуля
        keyboard = InlineKeyboardBuilder()
        keyboard.row(
            InlineKeyboardButton(text="2", callback_data="module_2"),
            InlineKeyboardButton(text="3", callback_data="module_3"),
            InlineKeyboardButton(text="4", callback_data="module_4")
        )
        keyboard.row(
            InlineKeyboardButton(text="5", callback_data="module_5"),
            InlineKeyboardButton(text="6", callback_data="module_6"),
            InlineKeyboardButton(text="7-8", callback_data="module_7_8")
        )
        keyboard.row(InlineKeyboardButton(text="🔢 Ввод номера асаны", callback_data="input_pose"))

    await message.answer("Выберите номер асаны ⬇️", reply_markup=keyboard.as_markup())
    await state.set_state(UserStates.pose_selection)


# Обработчики разделов асаны
@dp.message(StateFilter(UserStates.waiting_for_section))
async def process_section(message: types.Message, state: FSMContext):
    # Получаем данные из состояния
    data = await state.get_data()
    pose_number = data.get('current_pose')
    last_section_message_id = data.get('last_section_message_id')

    # Удаляем предыдущее сообщение с разделом, если оно есть
    if last_section_message_id:
        try:
            await bot.delete_message(message.chat.id, last_section_message_id)
        except Exception as e:
            logger.error(f"Не удалось удалить предыдущее сообщение: {e}")

    # Определяем, какой раздел был выбран
    section_text = message.text
    section_mapping = {
        "‼️ • Ограничения •": "limitations",
        "🧱 • Подводящие •": "lead_ups",
        "🏠 • Отстройка •": "alignment",
        "🌱 • Упрощения •": "simplifications",
        "🦾 • Биомеханика •": "biomechanics",
        "🤕 • Травмы •": "injuries",
        "🪬 • Правки •": "adjustments",
        "🍊 • Польза •": "benefits",
        "🌳 • Усложнения •": "complications"  # Добавлено
    }

    if section_text not in section_mapping:
        return

    section_field = section_mapping[section_text]

    # Получаем информацию об асане
    pose_info = db.get_pose(pose_number)

    if not pose_info:
        await message.answer("❌ Информация об асане не найдена.")
        return

    # Получаем текст для выбранного раздела
    section_content = pose_info.get(section_field)

    if not section_content:
        section_content = "Информация для этого раздела пока не добавлена."

    # Отправляем сообщение с информацией раздела
    section_message = await message.answer(
        f"<b>Асана {pose_number} - {section_text}</b>\n\n{section_content}",
        parse_mode=ParseMode.HTML
    )

    # Сохраняем ID сообщения с разделом для последующего удаления
    await state.update_data(last_section_message_id=section_message.message_id)


# Запуск бота
async def main():
    try:
        logger.info("Бот запущен")
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Ошибка при запуске бота: {e}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())