from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database as db
from keyboards import admin_kb, admin_menu_kb, cancel_kb
from config import ADMIN_ID

router = Router()


class AdminStates(StatesGroup):
    waiting_broadcast = State()


def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


# --- Админ-панель ---

@router.message(F.text == "⚙️ Админ-панель")
async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещён.")
        return
    await message.answer("⚙️ Админ-панель:", reply_markup=admin_kb())


# --- Статистика ---

@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещён.")
        return

    users_count = db.get_users_count()
    notes_count = db.get_notes_count()
    lists_count = db.get_lists_count()

    text = (
        "📊 <b>Статистика бота</b>\n\n"
        f"👥 Пользователей: {users_count}\n"
        f"📝 Заметок: {notes_count}\n"
        f"📋 Перечней: {lists_count}\n"
    )
    await callback.message.edit_text(text, reply_markup=admin_kb(), parse_mode="HTML")
    await callback.answer()


# --- Список пользователей ---

@router.callback_query(F.data == "admin_users")
async def admin_users(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещён.")
        return

    users = db.get_all_users()
    if not users:
        await callback.message.edit_text("Пользователей пока нет.", reply_markup=admin_kb())
        await callback.answer()
        return

    text = "👥 <b>Пользователи</b>\n\n"
    for i, user in enumerate(users[:50], 1):
        username = f"@{user['username']}" if user['username'] else "без username"
        name = user['first_name'] or ""
        if user['last_name']:
            name += f" {user['last_name']}"
        text += f"{i}. {name} ({username}) — ID: {user['user_id']}\n"

    if len(users) > 50:
        text += f"\n... и ещё {len(users) - 50}"

    await callback.message.edit_text(text, reply_markup=admin_kb(), parse_mode="HTML")
    await callback.answer()


# --- Рассылка ---

@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещён.")
        return

    await state.set_state(AdminStates.waiting_broadcast)
    await callback.message.answer(
        "📢 Введите текст для рассылки всем пользователям:",
        reply_markup=cancel_kb()
    )
    await callback.answer()


@router.message(AdminStates.waiting_broadcast)
async def admin_broadcast_send(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return

    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("Рассылка отменена.", reply_markup=admin_menu_kb())
        return

    users = db.get_all_users()
    sent = 0
    failed = 0

    for user in users:
        try:
            await message.bot.send_message(user["user_id"], message.text)
            sent += 1
        except Exception:
            failed += 1

    await state.clear()
    await message.answer(
        f"📢 Рассылка завершена!\n✅ Отправлено: {sent}\n❌ Не удалось: {failed}",
        reply_markup=admin_menu_kb()
    )


def register_admin_handlers(dp):
    dp.include_router(router)
