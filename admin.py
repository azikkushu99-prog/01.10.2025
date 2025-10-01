from aiogram import Router, types, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile

import config  # Импортируем config для доступа к ADMIN_IDS
from db import db

# Создаем роутер для админских команд
admin_router = Router()

# Состояния для админки
class AdminStates(StatesGroup):
    waiting_for_pose_selection = State()
    waiting_for_text = State()
    waiting_for_photo = State()
    waiting_for_section_selection = State()
    waiting_for_section_text = State()


# Функция для проверки прав администратора
def is_admin(user_id: int) -> bool:
    return user_id in config.ADMIN_IDS  # Проверяем наличие user_id в списке ADMIN_IDS


# Функция для отправки фото модуля в админке
async def send_admin_module_photo(module_name, message):
    photo_mapping = {
        "2": "Photo1/асаны 2 модуля.jpg",
        "3": "Photo1/асаны 3 модуля.jpg",
        "4": "Photo1/асаны 4 модуля.jpg",
        "5": "Photo1/асаны 5 модуля.jpg",
        "6": "Photo1/асаны 6 модуля.jpg",
        "7_8": "Photo1/асаны 7-8 модуля.jpg"
    }

    photo_path = photo_mapping.get(module_name)
    if photo_path:
        try:
            photo = FSInputFile(photo_path)
            await message.answer_photo(photo)
        except Exception as e:
            print(f"Не удалось отправить фото для модуля {module_name}: {e}")
    else:
        print(f"Фото для модуля {module_name} не найдено")


# Обработчик команды /admin
@admin_router.message(Command("admin"))
async def cmd_admin(message: types.Message):
    # Проверяем, является ли пользователь администратором
    if not is_admin(message.from_user.id):
        await message.answer("⛔️ У вас нет доступа к этой команде.")
        return

    # Если пользователь админ - показываем админ-панель
    admin_text = "⚙️ Панель администратора"

    # Клавиатура для админки
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✏️ Изменить асану", callback_data="admin_edit_pose")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="✉️ Рассылка", callback_data="admin_broadcast")]
    ])

    await message.answer(admin_text, reply_markup=keyboard)


# Обработчик кнопки "Изменить асану"
@admin_router.callback_query(lambda c: c.data == "admin_edit_pose")
async def admin_edit_pose(callback_query: types.CallbackQuery, state: FSMContext):
    # Проверяем права доступа
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("⛔️ У вас нет доступа к этому функционалу.", show_alert=True)
        return

    await callback_query.answer()

    # Создаем клавиатуру с модулями
    keyboard = InlineKeyboardBuilder()

    # Первый ряд: модули 2, 3, 4
    keyboard.row(
        InlineKeyboardButton(text="2", callback_data="admin_module_2"),
        InlineKeyboardButton(text="3", callback_data="admin_module_3"),
        InlineKeyboardButton(text="4", callback_data="admin_module_4")
    )
    # Второй ряд: модули 5, 6, 7-8
    keyboard.row(
        InlineKeyboardButton(text="5", callback_data="admin_module_5"),
        InlineKeyboardButton(text="6", callback_data="admin_module_6"),
        InlineKeyboardButton(text="7-8", callback_data="admin_module_7_8")
    )

    await callback_query.message.answer(
        "Выберите модуль для редактирования ⬇️",
        reply_markup=keyboard.as_markup()
    )
    await state.set_state(AdminStates.waiting_for_pose_selection)


# Функция для создания клавиатуры с асанами для админа
def create_admin_poses_keyboard(module_name, start, end, rows_config):
    keyboard = InlineKeyboardBuilder()

    # Добавляем кнопки с номерами асан
    for i in range(start, end + 1):
        keyboard.button(text=str(i), callback_data=f"admin_pose_{i}")

    # Распределяем кнопки по рядам согласно конфигурации
    keyboard.adjust(*rows_config)

    # Добавляем кнопку возврата
    keyboard.row(InlineKeyboardButton(text="⬅️ Назад к модулям", callback_data="admin_back_to_modules"))

    return keyboard


# Обработчики выбора модуля для редактирования
@admin_router.callback_query(lambda c: c.data.startswith("admin_module_"))
async def admin_process_module(callback_query: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("⛔️ У вас нет доступа.", show_alert=True)
        return

    await callback_query.answer()
    module_data = callback_query.data.replace("admin_module_", "")

    # Сохраняем выбранный модуль в состоянии
    await state.update_data(selected_module=module_data)

    # Отправляем фото модуля
    await send_admin_module_photo(module_data, callback_query.message)

    # Создаем клавиатуру с номерами асан в зависимости от модуля
    if module_data == "2":
        keyboard = create_admin_poses_keyboard("2", 1, 13, [7, 6])
    elif module_data == "3":
        keyboard = create_admin_poses_keyboard("3", 14, 24, [6, 5])
    elif module_data == "4":
        keyboard = create_admin_poses_keyboard("4", 25, 39, [5, 5, 5])
    elif module_data == "5":
        keyboard = create_admin_poses_keyboard("5", 40, 52, [5, 5, 3])
    elif module_data == "6":
        keyboard = create_admin_poses_keyboard("6", 53, 66, [5, 5, 4])
    elif module_data == "7_8":
        keyboard = create_admin_poses_keyboard("7-8", 67, 73, [3, 3, 1])

    await callback_query.message.answer(
        "Выберите номер асаны для редактирования ⬇️",
        reply_markup=keyboard.as_markup()
    )
    await state.set_state(AdminStates.waiting_for_pose_selection)


# Обработчик выбора асаны для редактирования
@admin_router.callback_query(lambda c: c.data.startswith("admin_pose_"))
async def admin_process_pose_selection(callback_query: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("⛔️ У вас нет доступа.", show_alert=True)
        return

    await callback_query.answer()
    pose_number = int(callback_query.data.replace("admin_pose_", ""))

    # Сохраняем номер асаны в состоянии
    await state.update_data(selected_pose=pose_number)

    # Создаем клавиатуру для выбора раздела редактирования
    keyboard = InlineKeyboardBuilder()

    # Первый ряд
    keyboard.row(
        InlineKeyboardButton(text="📝 Основное описание", callback_data="admin_edit_main")
    )

    # Второй ряд
    keyboard.row(
        InlineKeyboardButton(text="‼️ Ограничения", callback_data="admin_edit_limitations"),
        InlineKeyboardButton(text="🧱 Подводящие", callback_data="admin_edit_lead_ups")
    )

    # Третий ряд
    keyboard.row(
        InlineKeyboardButton(text="🏠 Отстройка", callback_data="admin_edit_alignment"),
        InlineKeyboardButton(text="🌱 Упрощения", callback_data="admin_edit_simplifications")
    )

    # Четвертый ряд
    keyboard.row(
        InlineKeyboardButton(text="🦾 Биомеханика", callback_data="admin_edit_biomechanics"),
        InlineKeyboardButton(text="🤕 Травмы", callback_data="admin_edit_injuries")
    )

    # Пятый ряд
    keyboard.row(
        InlineKeyboardButton(text="🪬 Правки", callback_data="admin_edit_adjustments"),
        InlineKeyboardButton(text="🍊 Польза", callback_data="admin_edit_benefits")
    )

    # Шестой ряд - усложнения и назад в одном ряду
    keyboard.row(
        InlineKeyboardButton(text="🌳 Усложнения", callback_data="admin_edit_complications"),
        InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back_to_poses")
    )

    await callback_query.message.answer(
        f"Выберите раздел для редактирования асаны {pose_number}:",
        reply_markup=keyboard.as_markup()
    )
    await state.set_state(AdminStates.waiting_for_section_selection)


# Обработчик выбора раздела для редактирования
@admin_router.callback_query(lambda c: c.data.startswith("admin_edit_"),
                             StateFilter(AdminStates.waiting_for_section_selection))
async def admin_edit_section(callback_query: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("⛔️ У вас нет доступа.", show_alert=True)
        return

    await callback_query.answer()
    section = callback_query.data.replace("admin_edit_", "")

    # Сохраняем выбранный раздел в состоянии
    await state.update_data(selected_section=section)

    # Получаем данные из состояния
    data = await state.get_data()
    pose_number = data['selected_pose']

    # Получаем текущую информацию об асане
    pose_info = db.get_pose(pose_number)

    # Определяем название раздела для пользователя
    section_names = {
        "main": "основное описание",
        "limitations": "ограничения",
        "lead_ups": "подводящие",
        "alignment": "отстройка",
        "simplifications": "упрощения",
        "biomechanics": "биомеханика",
        "injuries": "травмы",
        "adjustments": "правки",
        "benefits": "польза",
        "complications": "усложнения"
    }

    section_name = section_names.get(section, "раздел")

    if pose_info:
        if section == "main":
            current_text = pose_info['description']
        else:
            current_text = pose_info.get(section, "")

        if current_text:
            message_text = f"Текущий текст раздела '{section_name}' для асаны {pose_number}:\n\n{current_text}\n\nВведите новый текст:"
        else:
            message_text = f"Текст для раздела '{section_name}' асаны {pose_number} пока не добавлен.\n\nВведите текст:"
    else:
        message_text = f"Асана {pose_number} не найдена. Введите текст для раздела '{section_name}':"

    await callback_query.message.answer(message_text)
    await state.set_state(AdminStates.waiting_for_section_text)


# Обработчик ввода текста для раздела
@admin_router.message(StateFilter(AdminStates.waiting_for_section_text))
async def admin_process_section_text(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer("⛔️ У вас нет доступа.")
        return

    text = message.text.strip()

    if not text:
        await message.answer("❌ Текст не может быть пустым.")
        return

    # Получаем данные из состояния
    data = await state.get_data()
    pose_number = data['selected_pose']
    section = data['selected_section']

    # Обновляем раздел в базе данных
    if section == "main":
        # Для основного описания используем существующий метод
        pose_info = db.get_pose(pose_number)
        db.update_pose(pose_number, pose_info['title'], text, pose_info.get('photo_file_id'))

        # После обновления основного описания предлагаем управление фото
        keyboard = InlineKeyboardBuilder()

        # Получаем текущую информацию об асане для проверки наличия фото
        current_pose_info = db.get_pose(pose_number)

        if current_pose_info.get('photo_file_id'):
            keyboard.row(InlineKeyboardButton(text="🖼️ Изменить фото", callback_data="admin_add_photo"))
            keyboard.row(InlineKeyboardButton(text="🗑️ Удалить фото", callback_data="admin_delete_photo"))
            keyboard.row(InlineKeyboardButton(text="⏭️ Пропустить", callback_data="admin_skip_photo"))
        else:
            keyboard.row(InlineKeyboardButton(text="🖼️ Добавить фото", callback_data="admin_add_photo"))
            keyboard.row(InlineKeyboardButton(text="⏭️ Пропустить", callback_data="admin_skip_photo"))

        await message.answer(
            "✅ Основное описание успешно обновлено! Теперь вы можете управлять фото асаны:",
            reply_markup=keyboard.as_markup()
        )
        await state.set_state(AdminStates.waiting_for_photo)

    else:
        # Для дополнительных разделов используем новый метод
        db.update_pose_section(pose_number, section, text)

        # Определяем название раздела для пользователя
        section_names = {
            "main": "основное описание",
            "limitations": "ограничения",
            "lead_ups": "подводящие",
            "alignment": "отстройка",
            "simplifications": "упрощения",
            "biomechanics": "биомеханика",
            "injuries": "травмы",
            "adjustments": "правки",
            "benefits": "польза",
            "complications": "усложнения"
        }

        section_name = section_names.get(section, "раздел")

        await message.answer(f"✅ Текст для раздела '{section_name}' асаны {pose_number} успешно обновлен!")

        # Предлагаем продолжить редактирование или вернуться
        keyboard = InlineKeyboardBuilder()
        keyboard.row(
            InlineKeyboardButton(text="✏️ Продолжить редактирование", callback_data=f"admin_pose_{pose_number}"))
        keyboard.row(InlineKeyboardButton(text="⬅️ Назад к модулям", callback_data="admin_back_to_modules"))

        await message.answer(
            "Что хотите сделать дальше?",
            reply_markup=keyboard.as_markup()
        )
        await state.set_state(AdminStates.waiting_for_pose_selection)


# Обработчик кнопки "Добавить фото"
@admin_router.callback_query(lambda c: c.data == "admin_add_photo")
async def admin_add_photo(callback_query: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("⛔️ У вас нет доступа.", show_alert=True)
        return

    await callback_query.answer()
    await callback_query.message.answer("📷 Отправьте фото для асаны:")


# Обработчик пропуска добавления фото
@admin_router.callback_query(lambda c: c.data == "admin_skip_photo")
async def admin_skip_photo(callback_query: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("⛔️ У вас нет доступа.", show_alert=True)
        return

    await callback_query.answer()

    state_data = await state.get_data()
    pose_number = state_data['selected_pose']

    # Получаем обновленную информацию об асане
    pose_info = db.get_pose(pose_number)

    # Формируем сообщение с результатом
    result_text = f"✅ Асана {pose_number} успешно обновлена!\n\n"
    result_text += f"<b>Текст:</b> {pose_info['description']}\n"
    result_text += f"<b>Фото:</b> {'✅' if pose_info.get('photo_file_id') else '❌'}"

    await callback_query.message.answer(result_text, parse_mode=ParseMode.HTML)
    await state.clear()


# Обработчик удаления фото
@admin_router.callback_query(lambda c: c.data == "admin_delete_photo")
async def admin_delete_photo(callback_query: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("⛔️ У вас нет доступа.", show_alert=True)
        return

    await callback_query.answer()

    state_data = await state.get_data()
    pose_number = state_data['selected_pose']

    # Удаляем фото из базы данных
    db.delete_pose_photo(pose_number)

    # Получаем обновленную информацию об асане
    pose_info = db.get_pose(pose_number)

    result_text = f"✅ Асана {pose_number} успешно обновлена! Фото удалено.\n\n"
    result_text += f"<b>Текст:</b> {pose_info['description']}"

    await callback_query.message.answer(result_text, parse_mode=ParseMode.HTML)
    await state.clear()


# Обработчик получения фото от админа
@admin_router.message(F.photo, StateFilter(AdminStates.waiting_for_photo))
async def admin_process_photo(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer("⛔️ У вас нет доступа.")
        return

    # Получаем file_id самого большого размера фото
    photo_file_id = message.photo[-1].file_id

    state_data = await state.get_data()
    pose_number = state_data['selected_pose']

    # Получаем текущую информацию об асане для обновления
    pose_info = db.get_pose(pose_number)

    # Обновляем фото в базе данных
    db.update_pose(pose_number, pose_info['title'], pose_info['description'], photo_file_id)

    # Получаем обновленную информацию
    updated_pose_info = db.get_pose(pose_number)

    # Формируем сообщение с результатом
    result_text = f"✅ Асана {pose_number} успешно обновлена!\n\n"
    result_text += f"<b>Текст:</b> {updated_pose_info['description']}\n"
    result_text += f"<b>Фото:</b> ✅"

    # Отправляем фото с описанием
    await message.answer_photo(
        photo_file_id,
        caption=result_text,
        parse_mode=ParseMode.HTML
    )
    await state.clear()


# Обработчик возврата к выбору модуля
@admin_router.callback_query(lambda c: c.data == "admin_back_to_modules")
async def admin_back_to_modules(callback_query: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("⛔️ У вас нет доступа.", show_alert=True)
        return

    await callback_query.answer()

    # Создаем клавиатуру с модулями
    keyboard = InlineKeyboardBuilder()

    # Первый ряд: модули 2, 3, 4
    keyboard.row(
        InlineKeyboardButton(text="2", callback_data="admin_module_2"),
        InlineKeyboardButton(text="3", callback_data="admin_module_3"),
        InlineKeyboardButton(text="4", callback_data="admin_module_4")
    )
    # Второй ряд: модули 5, 6, 7-8
    keyboard.row(
        InlineKeyboardButton(text="5", callback_data="admin_module_5"),
        InlineKeyboardButton(text="6", callback_data="admin_module_6"),
        InlineKeyboardButton(text="7-8", callback_data="admin_module_7_8")
    )

    await callback_query.message.answer(
        "Выберите модуль для редактирования ⬇️",
        reply_markup=keyboard.as_markup()
    )
    await state.set_state(AdminStates.waiting_for_pose_selection)


# Обработчик возврата к выбору асаны
@admin_router.callback_query(lambda c: c.data == "admin_back_to_poses")
async def admin_back_to_poses(callback_query: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("⛔️ У вас нет доступа.", show_alert=True)
        return

    await callback_query.answer()

    data = await state.get_data()
    module_data = data.get('selected_module')

    # Отправляем фото модуля
    await send_admin_module_photo(module_data, callback_query.message)

    # Создаем клавиатуру с номерами асан в зависимости от модуля
    if module_data == "2":
        keyboard = create_admin_poses_keyboard("2", 1, 13, [7, 6])
    elif module_data == "3":
        keyboard = create_admin_poses_keyboard("3", 14, 24, [6, 5])
    elif module_data == "4":
        keyboard = create_admin_poses_keyboard("4", 25, 39, [5, 5, 5])
    elif module_data == "5":
        keyboard = create_admin_poses_keyboard("5", 40, 52, [5, 5, 3])
    elif module_data == "6":
        keyboard = create_admin_poses_keyboard("6", 53, 66, [5, 5, 4])
    elif module_data == "7_8":
        keyboard = create_admin_poses_keyboard("7-8", 67, 73, [3, 3, 1])

    await callback_query.message.answer(
        "Выберите номер асаны для редактирования ⬇️",
        reply_markup=keyboard.as_markup()
    )
    await state.set_state(AdminStates.waiting_for_pose_selection)


# Заглушка для других функций админки
@admin_router.callback_query(
    lambda c: c.data.startswith("admin_") and not c.data.startswith("admin_edit_pose") and not c.data.startswith(
        "admin_module_") and not c.data.startswith("admin_pose_") and c.data not in ["admin_add_photo",
                                                                                     "admin_skip_photo",
                                                                                     "admin_delete_photo",
                                                                                     "admin_back_to_modules",
                                                                                     "admin_back_to_poses"])
async def admin_features(callback_query: types.CallbackQuery):
    # Проверяем права доступа для инлайн-кнопок админки
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("⛔️ У вас нет доступа к этому функционалу.", show_alert=True)
        return

    await callback_query.answer()
    await callback_query.message.answer("🚧 Функционал админ-панели в разработке!")