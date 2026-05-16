import sqlite3
from datetime import datetime
from config import DATABASE_PATH


def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Таблица пользователей
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            registered_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Таблица заметок
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT,
            media_file_id TEXT,
            media_type TEXT,
            is_done INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)

    # Таблица перечней (списков)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)

    # Таблица пунктов перечня
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS list_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            list_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            is_done INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (list_id) REFERENCES lists(id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()


# === Пользователи ===

def register_user(user_id, username, first_name, last_name):
    conn = get_connection()
    conn.execute("""
        INSERT OR REPLACE INTO users (user_id, username, first_name, last_name)
        VALUES (?, ?, ?, ?)
    """, (user_id, username, first_name, last_name))
    conn.commit()
    conn.close()


def get_all_users():
    conn = get_connection()
    users = conn.execute("SELECT * FROM users").fetchall()
    conn.close()
    return users


def get_users_count():
    conn = get_connection()
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    conn.close()
    return count


# === Заметки ===

def create_note(user_id, title, content=None, media_file_id=None, media_type=None):
    conn = get_connection()
    cursor = conn.execute("""
        INSERT INTO notes (user_id, title, content, media_file_id, media_type)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, title, content, media_file_id, media_type))
    note_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return note_id


def get_user_notes(user_id):
    conn = get_connection()
    notes = conn.execute("""
        SELECT * FROM notes WHERE user_id = ? ORDER BY created_at DESC
    """, (user_id,)).fetchall()
    conn.close()
    return notes


def get_note(note_id):
    conn = get_connection()
    note = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    conn.close()
    return note


def update_note_title(note_id, title):
    conn = get_connection()
    conn.execute("""
        UPDATE notes SET title = ?, updated_at = ? WHERE id = ?
    """, (title, datetime.now().isoformat(), note_id))
    conn.commit()
    conn.close()


def update_note_content(note_id, content):
    conn = get_connection()
    conn.execute("""
        UPDATE notes SET content = ?, updated_at = ? WHERE id = ?
    """, (content, datetime.now().isoformat(), note_id))
    conn.commit()
    conn.close()


def update_note_media(note_id, media_file_id, media_type):
    conn = get_connection()
    conn.execute("""
        UPDATE notes SET media_file_id = ?, media_type = ?, updated_at = ? WHERE id = ?
    """, (media_file_id, media_type, datetime.now().isoformat(), note_id))
    conn.commit()
    conn.close()


def toggle_note_done(note_id):
    conn = get_connection()
    note = conn.execute("SELECT is_done FROM notes WHERE id = ?", (note_id,)).fetchone()
    if note:
        new_status = 0 if note["is_done"] else 1
        conn.execute("""
            UPDATE notes SET is_done = ?, updated_at = ? WHERE id = ?
        """, (new_status, datetime.now().isoformat(), note_id))
        conn.commit()
    conn.close()
    return new_status if note else None


def delete_note(note_id):
    conn = get_connection()
    conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    conn.commit()
    conn.close()


def search_notes(user_id, query):
    conn = get_connection()
    notes = conn.execute("""
        SELECT * FROM notes WHERE user_id = ? AND (title LIKE ? OR content LIKE ?)
        ORDER BY created_at DESC
    """, (user_id, f"%{query}%", f"%{query}%")).fetchall()
    conn.close()
    return notes


def get_notes_count():
    conn = get_connection()
    count = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
    conn.close()
    return count


# === Перечни ===

def create_list(user_id, title):
    conn = get_connection()
    cursor = conn.execute("""
        INSERT INTO lists (user_id, title) VALUES (?, ?)
    """, (user_id, title))
    list_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return list_id


def get_user_lists(user_id):
    conn = get_connection()
    lists = conn.execute("""
        SELECT * FROM lists WHERE user_id = ? ORDER BY created_at DESC
    """, (user_id,)).fetchall()
    conn.close()
    return lists


def get_list(list_id):
    conn = get_connection()
    lst = conn.execute("SELECT * FROM lists WHERE id = ?", (list_id,)).fetchone()
    conn.close()
    return lst


def update_list_title(list_id, title):
    conn = get_connection()
    conn.execute("""
        UPDATE lists SET title = ?, updated_at = ? WHERE id = ?
    """, (title, datetime.now().isoformat(), list_id))
    conn.commit()
    conn.close()


def delete_list(list_id):
    conn = get_connection()
    conn.execute("DELETE FROM lists WHERE id = ?", (list_id,))
    conn.commit()
    conn.close()


def add_list_item(list_id, text):
    conn = get_connection()
    cursor = conn.execute("""
        INSERT INTO list_items (list_id, text) VALUES (?, ?)
    """, (list_id, text))
    item_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return item_id


def get_list_items(list_id):
    conn = get_connection()
    items = conn.execute("""
        SELECT * FROM list_items WHERE list_id = ? ORDER BY created_at ASC
    """, (list_id,)).fetchall()
    conn.close()
    return items


def toggle_list_item(item_id):
    conn = get_connection()
    item = conn.execute("SELECT is_done FROM list_items WHERE id = ?", (item_id,)).fetchone()
    if item:
        new_status = 0 if item["is_done"] else 1
        conn.execute("UPDATE list_items SET is_done = ? WHERE id = ?", (new_status, item_id))
        conn.commit()
    conn.close()
    return new_status if item else None


def delete_list_item(item_id):
    conn = get_connection()
    conn.execute("DELETE FROM list_items WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()


def get_lists_count():
    conn = get_connection()
    count = conn.execute("SELECT COUNT(*) FROM lists").fetchone()[0]
    conn.close()
    return count
