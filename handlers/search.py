from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database as db
from keyboards import notes_list_kb, cancel_kb, main_menu_kb, admin_menu_kb
from config import ADMIN_ID

router = Router()


class SearchStates(StatesGroup):
    waiting_query = State()


def get_menu_kb(user_id):
    return admin_menu_kb() if user_id == ADMIN_ID else main_menu_kb()


@router.message(F.text == "🔍 Поиск")
async def search_start(message: Message, state: FSMContext):
    await state.set_state(SearchStates.waiting_query)
    await message.answer("Введите поисковый запрос:", reply_markup=cancel_kb())


@router.message(SearchStates.waiting_query)
async def search_execute(message: Message, state: FSMContext):
    if message.text == "❌ Отмена":
        await state.clear()
        await message.answer("Отменено.", reply_markup=get_menu_kb(message.from_user.id))
        return

    query = message.text
    notes = db.search_notes(message.from_user.id, query)
    await state.clear()

    if not notes:
        await message.answer(
            f"🔍 По запросу «{query}» ничего не найдено.",
            reply_markup=get_menu_kb(message.from_user.id)
        )
    else:
        await message.answer(
            f"🔍 Найдено заметок: {len(notes)}",
            reply_markup=notes_list_kb(notes)
        )


def register_search_handlers(dp):
    dp.include_router(router)
