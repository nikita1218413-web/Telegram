from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database as db
from keyboards import (
    notes_list_kb, note_actions_kb, note_edit_kb,
    note_confirm_delete_kb, cancel_kb, main_menu_kb, admin_menu_kb
)
from config import ADMIN_ID

router = Router()


class NoteStates(StatesGroup):
    waiting_title = State()
    waiting_content = State()
    editing_title = State()
    editing_content = State()
    waiting_media = State()


def get_menu_kb(user_id):
    return admin_menu_kb() if user_id == ADMIN_ID else main_menu_kb()


# --- Список заметок ---

@router.message(F.text == "📝 Мои заметки")
async def show_notes(message: Message):
    notes = db.get_user_notes(message.from_user.id)
    if not notes:
        await message.answer("У вас пока нет заметок. Нажмите «➕ Новая заметка» чтобы создать.")
        return
    await message.answer("📝 Ваши заметки:", reply_markup=notes_list_kb(notes))


# --- Создание заметки ---

@router.message(F.text == "➕ Новая заметка")
async def new_note_start(message: Message, state: FSMContext):
    await state.set_state(NoteStates.waiting_title)
    await message.answer("Введите заголовок заметки:", reply_markup=cancel_kb())


@router.message(NoteStates.waiting_title)
async def new_note_title(message: Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("Отменено.", reply_markup=get_menu_kb(message.from_user.id))
        return
    await state.update_data(title=message.text)
    await state.set_state(NoteStates.waiting_content)
    await message.answer(
        "Теперь введите текст заметки (или отправьте фото/документ для прикрепления медиа, или нажмите «❌ Отмена» чтобы создать без текста):",
        reply_markup=cancel_kb()
    )


@router.message(NoteStates.waiting_content)
async def new_note_content(message: Message, state: FSMContext):
    data = await state.get_data()
    title = data["title"]
    user_id = message.from_user.id

    if message.text == "❌ Отмена":
        # Создаём заметку только с заголовком
        note_id = db.create_note(user_id, title)
        await state.clear()
        await message.answer(
            f"✅ Заметка «{title}» создана!",
            reply_markup=get_menu_kb(user_id)
        )
        return

    media_file_id = None
    media_type = None
    content = None

    if message.photo:
        media_file_id = message.photo[-1].file_id
        media_type = "photo"
        content = message.caption
    elif message.document:
        media_file_id = message.document.file_id
        media_type = "document"
        content = message.caption
    elif message.video:
        media_file_id = message.video.file_id
        media_type = "video"
        content = message.caption
    else:
        content = message.text

    note_id = db.create_note(user_id, title, content, media_file_id, media_type)
    await state.clear()
    await message.answer(
        f"✅ Заметка «{title}» создана!",
        reply_markup=get_menu_kb(user_id)
    )


# --- Просмотр заметки ---

@router.callback_query(F.data.startswith("note:"))
async def view_note(callback: CallbackQuery):
    note_id = int(callback.data.split(":")[1])
    note = db.get_note(note_id)
    if not note:
        await callback.answer("Заметка не найдена.")
        return

    status = "✅ Выполнено" if note["is_done"] else "⬜ Не выполнено"
    text = f"📝 <b>{note['title']}</b>\n\n"
    if note["content"]:
        text += f"{note['content']}\n\n"
    text += f"Статус: {status}\n"
    text += f"📅 Создано: {note['created_at'][:16]}"
    if note["media_file_id"]:
        text += f"\n📎 Прикреплено: {note['media_type']}"

    if note["media_file_id"] and note["media_type"] == "photo":
        await callback.message.delete()
        await callback.message.answer_photo(
            photo=note["media_file_id"],
            caption=text,
            reply_markup=note_actions_kb(note_id),
            parse_mode="HTML"
        )
    else:
        await callback.message.edit_text(
            text, reply_markup=note_actions_kb(note_id), parse_mode="HTML"
        )
    await callback.answer()


# --- Переключение статуса ---

@router.callback_query(F.data.startswith("note_toggle:"))
async def toggle_note(callback: CallbackQuery):
    note_id = int(callback.data.split(":")[1])
    new_status = db.toggle_note_done(note_id)
    if new_status is not None:
        status_text = "✅ Выполнено" if new_status else "⬜ Не выполнено"
        await callback.answer(f"Статус: {status_text}")
        # Обновляем просмотр
        note = db.get_note(note_id)
        status = "✅ Выполнено" if note["is_done"] else "⬜ Не выполнено"
        text = f"📝 <b>{note['title']}</b>\n\n"
        if note["content"]:
            text += f"{note['content']}\n\n"
        text += f"Статус: {status}\n"
        text += f"📅 Создано: {note['created_at'][:16]}"
        if note["media_file_id"]:
            text += f"\n📎 Прикреплено: {note['media_type']}"
        try:
            await callback.message.edit_text(
                text, reply_markup=note_actions_kb(note_id), parse_mode="HTML"
            )
        except Exception:
            pass
    else:
        await callback.answer("Ошибка.")


# --- Редактирование ---

@router.callback_query(F.data.startswith("note_edit:"))
async def edit_note_menu(callback: CallbackQuery):
    note_id = int(callback.data.split(":")[1])
    await callback.message.edit_text(
        "Что хотите изменить?",
        reply_markup=note_edit_kb(note_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("note_edit_title:"))
async def edit_note_title_start(callback: CallbackQuery, state: FSMContext):
    note_id = int(callback.data.split(":")[1])
    await state.set_state(NoteStates.editing_title)
    await state.update_data(edit_note_id=note_id)
    await callback.message.answer("Введите новый заголовок:", reply_markup=cancel_kb())
    await callback.answer()


@router.message(NoteStates.editing_title)
async def edit_note_title_finish(message: Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("Отменено.", reply_markup=get_menu_kb(message.from_user.id))
        return
    data = await state.get_data()
    note_id = data["edit_note_id"]
    db.update_note_title(note_id, message.text)
    await state.clear()
    await message.answer(
        f"✅ Заголовок обновлён!",
        reply_markup=get_menu_kb(message.from_user.id)
    )


@router.callback_query(F.data.startswith("note_edit_content:"))
async def edit_note_content_start(callback: CallbackQuery, state: FSMContext):
    note_id = int(callback.data.split(":")[1])
    await state.set_state(NoteStates.editing_content)
    await state.update_data(edit_note_id=note_id)
    await callback.message.answer("Введите новый текст заметки:", reply_markup=cancel_kb())
    await callback.answer()


@router.message(NoteStates.editing_content)
async def edit_note_content_finish(message: Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("Отменено.", reply_markup=get_menu_kb(message.from_user.id))
        return
    data = await state.get_data()
    note_id = data["edit_note_id"]
    db.update_note_content(note_id, message.text)
    await state.clear()
    await message.answer(
        "✅ Текст обновлён!",
        reply_markup=get_menu_kb(message.from_user.id)
    )


# --- Прикрепление медиа ---

@router.callback_query(F.data.startswith("note_media:"))
async def note_media_start(callback: CallbackQuery, state: FSMContext):
    note_id = int(callback.data.split(":")[1])
    await state.set_state(NoteStates.waiting_media)
    await state.update_data(edit_note_id=note_id)
    await callback.message.answer(
        "Отправьте фото, видео или документ для прикрепления:",
        reply_markup=cancel_kb()
    )
    await callback.answer()


@router.message(NoteStates.waiting_media)
async def note_media_finish(message: Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("Отменено.", reply_markup=get_menu_kb(message.from_user.id))
        return

    data = await state.get_data()
    note_id = data["edit_note_id"]

    media_file_id = None
    media_type = None

    if message.photo:
        media_file_id = message.photo[-1].file_id
        media_type = "photo"
    elif message.document:
        media_file_id = message.document.file_id
        media_type = "document"
    elif message.video:
        media_file_id = message.video.file_id
        media_type = "video"
    else:
        await message.answer("Пожалуйста, отправьте фото, видео или документ.")
        return

    db.update_note_media(note_id, media_file_id, media_type)
    await state.clear()
    await message.answer(
        "✅ Медиа прикреплено!",
        reply_markup=get_menu_kb(message.from_user.id)
    )


# --- Удаление ---

@router.callback_query(F.data.startswith("note_delete:"))
async def delete_note_confirm(callback: CallbackQuery):
    note_id = int(callback.data.split(":")[1])
    await callback.message.edit_text(
        "⚠️ Вы уверены, что хотите удалить эту заметку?",
        reply_markup=note_confirm_delete_kb(note_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("note_confirm_del:"))
async def delete_note_final(callback: CallbackQuery):
    note_id = int(callback.data.split(":")[1])
    db.delete_note(note_id)
    await callback.message.edit_text("🗑 Заметка удалена.")
    await callback.answer("Удалено!")


# --- Назад к списку ---

@router.callback_query(F.data == "notes_back")
async def notes_back(callback: CallbackQuery):
    notes = db.get_user_notes(callback.from_user.id)
    if not notes:
        await callback.message.edit_text("У вас пока нет заметок.")
    else:
        await callback.message.edit_text("📝 Ваши заметки:", reply_markup=notes_list_kb(notes))
    await callback.answer()


def register_notes_handlers(dp):
    dp.include_router(router)
