from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database as db
from keyboards import (
    lists_list_kb, list_actions_kb, list_items_kb,
    list_confirm_delete_kb, cancel_kb, main_menu_kb, admin_menu_kb
)
from config import ADMIN_ID

router = Router()


class ListStates(StatesGroup):
    waiting_title = State()
    waiting_item = State()
    renaming = State()


def get_menu_kb(user_id):
    return admin_menu_kb() if user_id == ADMIN_ID else main_menu_kb()


# --- Список перечней ---

@router.message(F.text == "📋 Мои перечни")
async def show_lists(message: Message):
    lists = db.get_user_lists(message.from_user.id)
    if not lists:
        await message.answer("У вас пока нет перечней. Нажмите «➕ Новый перечень» чтобы создать.")
        return
    await message.answer("📋 Ваши перечни:", reply_markup=lists_list_kb(lists))


# --- Создание перечня ---

@router.message(F.text == "➕ Новый перечень")
async def new_list_start(message: Message, state: FSMContext):
    await state.set_state(ListStates.waiting_title)
    await message.answer("Введите название перечня:", reply_markup=cancel_kb())


@router.message(ListStates.waiting_title)
async def new_list_title(message: Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("Отменено.", reply_markup=get_menu_kb(message.from_user.id))
        return
    list_id = db.create_list(message.from_user.id, message.text)
    await state.clear()
    await message.answer(
        f"✅ Перечень «{message.text}» создан!\nТеперь можете добавлять пункты.",
        reply_markup=get_menu_kb(message.from_user.id)
    )


# --- Просмотр перечня ---

@router.callback_query(F.data.startswith("list:"))
async def view_list(callback: CallbackQuery):
    list_id = int(callback.data.split(":")[1])
    lst = db.get_list(list_id)
    if not lst:
        await callback.answer("Перечень не найден.")
        return

    items = db.get_list_items(list_id)
    text = f"📋 <b>{lst['title']}</b>\n\n"

    if items:
        for item in items:
            status = "✅" if item["is_done"] else "⬜"
            text += f"{status} {item['text']}\n"
        text += f"\n✅ Выполнено: {sum(1 for i in items if i['is_done'])}/{len(items)}"
    else:
        text += "Пусто. Добавьте пункты!"

    await callback.message.edit_text(
        text,
        reply_markup=list_items_kb(items, list_id),
        parse_mode="HTML"
    )
    await callback.answer()


# --- Действия над перечнем ---

@router.callback_query(F.data.startswith("list_actions:"))
async def list_actions(callback: CallbackQuery):
    list_id = int(callback.data.split(":")[1])
    lst = db.get_list(list_id)
    await callback.message.edit_text(
        f"⚙️ Действия для «{lst['title']}»:",
        reply_markup=list_actions_kb(list_id)
    )
    await callback.answer()


# --- Добавление пункта ---

@router.callback_query(F.data.startswith("list_add_item:"))
async def add_item_start(callback: CallbackQuery, state: FSMContext):
    list_id = int(callback.data.split(":")[1])
    await state.set_state(ListStates.waiting_item)
    await state.update_data(list_id=list_id)
    await callback.message.answer(
        "Введите текст пункта (или несколько пунктов, каждый с новой строки):",
        reply_markup=cancel_kb()
    )
    await callback.answer()


@router.message(ListStates.waiting_item)
async def add_item_finish(message: Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("Отменено.", reply_markup=get_menu_kb(message.from_user.id))
        return
    data = await state.get_data()
    list_id = data["list_id"]

    # Поддержка нескольких пунктов через новую строку
    items = [line.strip() for line in message.text.split("\n") if line.strip()]
    for item_text in items:
        db.add_list_item(list_id, item_text)

    await state.clear()
    count = len(items)
    await message.answer(
        f"✅ Добавлено пунктов: {count}",
        reply_markup=get_menu_kb(message.from_user.id)
    )


# --- Переключение пункта ---

@router.callback_query(F.data.startswith("item_toggle:"))
async def toggle_item(callback: CallbackQuery):
    item_id = int(callback.data.split(":")[1])
    new_status = db.toggle_list_item(item_id)
    if new_status is not None:
        status_text = "✅" if new_status else "⬜"
        await callback.answer(f"Статус: {status_text}")

        # Находим list_id через item и обновляем
        from database import get_connection
        conn = get_connection()
        item = conn.execute("SELECT list_id FROM list_items WHERE id = ?", (item_id,)).fetchone()
        conn.close()
        if item:
            list_id = item["list_id"]
            lst = db.get_list(list_id)
            items = db.get_list_items(list_id)
            text = f"📋 <b>{lst['title']}</b>\n\n"
            for it in items:
                s = "✅" if it["is_done"] else "⬜"
                text += f"{s} {it['text']}\n"
            text += f"\n✅ Выполнено: {sum(1 for i in items if i['is_done'])}/{len(items)}"
            try:
                await callback.message.edit_text(
                    text, reply_markup=list_items_kb(items, list_id), parse_mode="HTML"
                )
            except Exception:
                pass
    else:
        await callback.answer("Ошибка.")


# --- Удаление пункта ---

@router.callback_query(F.data.startswith("item_delete:"))
async def delete_item(callback: CallbackQuery):
    parts = callback.data.split(":")
    item_id = int(parts[1])
    list_id = int(parts[2])
    db.delete_list_item(item_id)
    await callback.answer("Пункт удалён!")

    lst = db.get_list(list_id)
    items = db.get_list_items(list_id)
    text = f"📋 <b>{lst['title']}</b>\n\n"
    if items:
        for it in items:
            s = "✅" if it["is_done"] else "⬜"
            text += f"{s} {it['text']}\n"
        text += f"\n✅ Выполнено: {sum(1 for i in items if i['is_done'])}/{len(items)}"
    else:
        text += "Пусто. Добавьте пункты!"

    try:
        await callback.message.edit_text(
            text, reply_markup=list_items_kb(items, list_id), parse_mode="HTML"
        )
    except Exception:
        pass


# --- Переименование ---

@router.callback_query(F.data.startswith("list_rename:"))
async def rename_list_start(callback: CallbackQuery, state: FSMContext):
    list_id = int(callback.data.split(":")[1])
    await state.set_state(ListStates.renaming)
    await state.update_data(list_id=list_id)
    await callback.message.answer("Введите новое название:", reply_markup=cancel_kb())
    await callback.answer()


@router.message(ListStates.renaming)
async def rename_list_finish(message: Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("Отменено.", reply_markup=get_menu_kb(message.from_user.id))
        return
    data = await state.get_data()
    list_id = data["list_id"]
    db.update_list_title(list_id, message.text)
    await state.clear()
    await message.answer(
        f"✅ Перечень переименован в «{message.text}»!",
        reply_markup=get_menu_kb(message.from_user.id)
    )


# --- Удаление перечня ---

@router.callback_query(F.data.startswith("list_delete:"))
async def delete_list_confirm(callback: CallbackQuery):
    list_id = int(callback.data.split(":")[1])
    await callback.message.edit_text(
        "⚠️ Вы уверены? Все пункты будут удалены!",
        reply_markup=list_confirm_delete_kb(list_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("list_confirm_del:"))
async def delete_list_final(callback: CallbackQuery):
    list_id = int(callback.data.split(":")[1])
    db.delete_list(list_id)
    await callback.message.edit_text("🗑 Перечень удалён.")
    await callback.answer("Удалено!")


# --- Назад ---

@router.callback_query(F.data == "lists_back")
async def lists_back(callback: CallbackQuery):
    lists = db.get_user_lists(callback.from_user.id)
    if not lists:
        await callback.message.edit_text("У вас пока нет перечней.")
    else:
        await callback.message.edit_text("📋 Ваши перечни:", reply_markup=lists_list_kb(lists))
    await callback.answer()


def register_lists_handlers(dp):
    dp.include_router(router)
