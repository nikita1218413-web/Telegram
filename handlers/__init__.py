from handlers.notes import register_notes_handlers
from handlers.lists import register_lists_handlers
from handlers.search import register_search_handlers
from handlers.share import register_share_handlers
from handlers.admin import register_admin_handlers


def register_all_handlers(dp):
    register_notes_handlers(dp)
    register_lists_handlers(dp)
    register_search_handlers(dp)
    register_share_handlers(dp)
    register_admin_handlers(dp)
