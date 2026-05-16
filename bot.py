import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.types import Message, BotCommand
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

from config import BOT_TOKEN, ADMIN_ID
from database import init_db, register_user
from keyboards import main_menu_kb, admin_menu_kb
from handlers import register_all_handlers


# Настройка логирования
logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)


async def set_commands(bot: Bot):
    commands = [
        BotCommand(command="start", description="Запустить бота"),
        BotCommand(command="help", description="Помощь"),
        BotCommand(command="notes", description="Мои заметки"),
        BotCommand(command="lists", description="Мои перечни"),
        BotCommand(command="search", description="Поиск по заметкам"),
    ]
    await bot.set_my_commands(commands)


async def main():
    # Инициализация БД
    init_db()

    # Создаём бота и диспетчер
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Регистрируем хендлеры
    register_all_handlers(dp)

    # --- Базовые команды ---

    @dp.message(lambda m: m.text == "/start")
    async def cmd_start(message: Message):
        user = message.from_user
        register_user(user.id, user.username, user.first_name, user.last_name)

        kb = admin_menu_kb() if user.id == ADMIN_ID else main_menu_kb()
        await message.answer(
            f"👋 Привет, {user.first_name}!\n\n"
            "Я бот для заметок и перечней. Вот что я умею:\n\n"
            "📝 <b>Заметки</b> — создавайте заметки с текстом и медиа\n"
            "📋 <b>Перечни</b> — создавайте списки с пунктами\n"
            "✅ <b>Статусы</b> — отмечайте выполнено/не выполнено\n"
            "🔍 <b>Поиск</b> — ищите по заметкам\n"
            "📤 <b>Шаринг</b> — делитесь в чатах\n\n"
            "Используйте кнопки ниже для навигации:",
            reply_markup=kb
        )

    @dp.message(lambda m: m.text == "/help")
    async def cmd_help(message: Message):
        await message.answer(
            "📖 <b>Справка</b>\n\n"
            "<b>Заметки:</b>\n"
            "• «➕ Новая заметка» — создать заметку\n"
            "• «📝 Мои заметки» — просмотреть все заметки\n"
            "• Можно прикреплять фото/видео/документы\n"
            "• Отмечайте выполнено/не выполнено\n\n"
            "<b>Перечни:</b>\n"
            "• «➕ Новый перечень» — создать список\n"
            "• «📋 Мои перечни» — просмотреть перечни\n"
            "• Добавляйте пункты и отмечайте выполненные\n\n"
            "<b>Другое:</b>\n"
            "• «🔍 Поиск» — поиск по заметкам\n"
            "• Делитесь заметками через inline-режим\n"
        )

    @dp.message(lambda m: m.text == "/notes")
    async def cmd_notes(message: Message):
        from handlers.notes import show_notes
        await show_notes(message)

    @dp.message(lambda m: m.text == "/lists")
    async def cmd_lists(message: Message):
        from handlers.lists import show_lists
        await show_lists(message)

    @dp.message(lambda m: m.text == "/search")
    async def cmd_search(message: Message, state):
        from handlers.search import search_start
        await search_start(message, state)

    # Установка команд
    await set_commands(bot)

    # Запуск
    logger.info("Бот запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
