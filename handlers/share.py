from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineQuery, InlineQueryResultArticle, InputTextMessageContent

import database as db
from keyboards import note_share_kb, list_share_kb

router = Router()


# --- Шаринг заметки (кнопка) ---

@router.callback_query(F.data.startswith("note_share:"))
async def share_note_menu(callback: CallbackQuery):
    note_id = int(callback.data.split(":")[1])
    note = db.get_note(note_id)
    if not note:
        await callback.answer("Заметка не найдена.")
        return
    await callback.message.edit_text(
        f"📤 Поделиться заметкой «{note['title']}»\n\n"
        "Нажмите кнопку ниже, чтобы отправить заметку в любой чат:",
        reply_markup=note_share_kb(note_id)
    )
    await callback.answer()


# --- Шаринг перечня (кнопка) ---

@router.callback_query(F.data.startswith("list_share:"))
async def share_list_menu(callback: CallbackQuery):
    list_id = int(callback.data.split(":")[1])
    lst = db.get_list(list_id)
    if not lst:
        await callback.answer("Перечень не найден.")
        return
    await callback.message.edit_text(
        f"📤 Поделиться перечнем «{lst['title']}»\n\n"
        "Нажмите кнопку ниже, чтобы отправить перечень в любой чат:",
        reply_markup=list_share_kb(list_id)
    )
    await callback.answer()


# --- Inline-режим для шаринга ---

@router.inline_query()
async def inline_share(query: InlineQuery):
    text = query.query.strip()
    results = []

    if text.startswith("note_"):
        try:
            note_id = int(text.replace("note_", ""))
            note = db.get_note(note_id)
            if note and note["user_id"] == query.from_user.id:
                status = "✅ Выполнено" if note["is_done"] else "⬜ Не выполнено"
                content_text = f"📝 {note['title']}\n\n"
                if note["content"]:
                    content_text += f"{note['content']}\n\n"
                content_text += f"Статус: {status}"

                results.append(InlineQueryResultArticle(
                    id=f"note_{note_id}",
                    title=f"📝 {note['title']}",
                    description=note["content"][:100] if note["content"] else "Без текста",
                    input_message_content=InputTextMessageContent(
                        message_text=content_text
                    )
                ))
        except (ValueError, TypeError):
            pass

    elif text.startswith("list_"):
        try:
            list_id = int(text.replace("list_", ""))
            lst = db.get_list(list_id)
            if lst and lst["user_id"] == query.from_user.id:
                items = db.get_list_items(list_id)
                content_text = f"📋 {lst['title']}\n\n"
                if items:
                    for item in items:
                        s = "✅" if item["is_done"] else "⬜"
                        content_text += f"{s} {item['text']}\n"
                    done = sum(1 for i in items if i["is_done"])
                    content_text += f"\n✅ Выполнено: {done}/{len(items)}"
                else:
                    content_text += "Пусто"

                results.append(InlineQueryResultArticle(
                    id=f"list_{list_id}",
                    title=f"📋 {lst['title']}",
                    description=f"Пунктов: {len(items)}",
                    input_message_content=InputTextMessageContent(
                        message_text=content_text
                    )
                ))
        except (ValueError, TypeError):
            pass

    await query.answer(results, cache_time=1, is_personal=True)


def register_share_handlers(dp):
    dp.include_router(router)
