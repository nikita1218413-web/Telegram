from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton


# === Главное меню ===

def main_menu_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📝 Мои заметки"), KeyboardButton(text="📋 Мои перечни")],
            [KeyboardButton(text="➕ Новая заметка"), KeyboardButton(text="➕ Новый перечень")],
            [KeyboardButton(text="🔍 Поиск")],
        ],
        resize_keyboard=True
    )


def admin_menu_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📝 Мои заметки"), KeyboardButton(text="📋 Мои перечни")],
            [KeyboardButton(text="➕ Новая заметка"), KeyboardButton(text="➕ Новый перечень")],
            [KeyboardButton(text="🔍 Поиск"), KeyboardButton(text="⚙️ Админ-панель")],
        ],
        resize_keyboard=True
    )


# === Заметки ===

def notes_list_kb(notes):
    buttons = []
    for note in notes:
        status = "✅" if note["is_done"] else "📝"
        buttons.append([InlineKeyboardButton(
            text=f"{status} {note['title'][:40]}",
            callback_data=f"note:{note['id']}"
        )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def note_actions_kb(note_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✏️ Редактировать", callback_data=f"note_edit:{note_id}"),
            InlineKeyboardButton(text="✅/❌ Статус", callback_data=f"note_toggle:{note_id}"),
        ],
        [
            InlineKeyboardButton(text="📎 Медиа", callback_data=f"note_media:{note_id}"),
            InlineKeyboardButton(text="📤 Поделиться", callback_data=f"note_share:{note_id}"),
        ],
        [
            InlineKeyboardButton(text="🗑 Удалить", callback_data=f"note_delete:{note_id}"),
            InlineKeyboardButton(text="◀️ Назад", callback_data="notes_back"),
        ],
    ])


def note_edit_kb(note_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📌 Заголовок", callback_data=f"note_edit_title:{note_id}"),
            InlineKeyboardButton(text="📄 Текст", callback_data=f"note_edit_content:{note_id}"),
        ],
        [InlineKeyboardButton(text="◀️ Назад", callback_data=f"note:{note_id}")],
    ])


def note_confirm_delete_kb(note_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"note_confirm_del:{note_id}"),
            InlineKeyboardButton(text="❌ Отмена", callback_data=f"note:{note_id}"),
        ],
    ])


def note_share_kb(note_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📤 Отправить в чат",
            switch_inline_query=f"note_{note_id}"
        )],
        [InlineKeyboardButton(text="◀️ Назад", callback_data=f"note:{note_id}")],
    ])


# === Перечни ===

def lists_list_kb(lists):
    buttons = []
    for lst in lists:
        buttons.append([InlineKeyboardButton(
            text=f"📋 {lst['title'][:40]}",
            callback_data=f"list:{lst['id']}"
        )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def list_actions_kb(list_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="➕ Добавить пункт", callback_data=f"list_add_item:{list_id}"),
            InlineKeyboardButton(text="✏️ Переименовать", callback_data=f"list_rename:{list_id}"),
        ],
        [
            InlineKeyboardButton(text="📤 Поделиться", callback_data=f"list_share:{list_id}"),
            InlineKeyboardButton(text="🗑 Удалить", callback_data=f"list_delete:{list_id}"),
        ],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="lists_back")],
    ])


def list_items_kb(items, list_id):
    buttons = []
    for item in items:
        status = "✅" if item["is_done"] else "⬜"
        buttons.append([
            InlineKeyboardButton(
                text=f"{status} {item['text'][:35]}",
                callback_data=f"item_toggle:{item['id']}"
            ),
            InlineKeyboardButton(
                text="🗑",
                callback_data=f"item_delete:{item['id']}:{list_id}"
            ),
        ])
    buttons.append([InlineKeyboardButton(text="⚙️ Действия", callback_data=f"list_actions:{list_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def list_confirm_delete_kb(list_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"list_confirm_del:{list_id}"),
            InlineKeyboardButton(text="❌ Отмена", callback_data=f"list:{list_id}"),
        ],
    ])


def list_share_kb(list_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📤 Отправить в чат",
            switch_inline_query=f"list_{list_id}"
        )],
        [InlineKeyboardButton(text="◀️ Назад", callback_data=f"list:{list_id}")],
    ])


# === Админ ===

def admin_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_users")],
        [InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_broadcast")],
    ])


# === Отмена ===

def cancel_kb():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Отмена")]],
        resize_keyboard=True
    )
