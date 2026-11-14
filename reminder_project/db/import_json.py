"""Перенос старых JSON-файлов в SQLite пакетными вставками."""

import json
import sys
from pathlib import Path

# Обеспечиваем импорт модулей проекта при прямом запуске скрипта
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from db.database import get_db, init_db, DB_PATH, DATA_DIR


def find_json_file(filename: str) -> Path:
    """Ищет JSON-файл в локальной папке data или в корневом репозитории."""
    candidates = [
        DATA_DIR / filename,
        PROJECT_ROOT.parent / "data" / filename,
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(f"Файл {filename} не найден ни в одной из папок data.")


def run_import() -> None:
    print(f"=== Инициализация базы данных: {DB_PATH} ===")
    init_db()

    notes_file = find_json_file("notes.json")
    reminders_file = find_json_file("reminders.json")

    print(f"Загрузка данных из: {notes_file} и {reminders_file}")
    with open(notes_file, "r", encoding="utf-8") as f:
        notes_raw = json.load(f)

    with open(reminders_file, "r", encoding="utf-8") as f:
        reminders_raw = json.load(f)

    # 1. Формируем тестовых пользователей
    users_data = [
        (1, "alex_dev", "alex@example.com", "Александр Разработчик", "2026-10-10 10:00:00"),
        (2, "anna_student", "anna@example.com", "Анна Смирнова", "2026-10-11 12:00:00"),
    ]

    # 2. Формируем категории
    categories_data = [
        (1, "Архитектура & Django", "Материалы по веб-разработке и Django", "2026-10-12 10:00:00"),
        (2, "Python & ООП", "Паттерны проектирования, классы и модульные тесты", "2026-10-12 11:00:00"),
        (3, "Окружение & CLI", "Настройка окружения, venv и консольные утилиты", "2026-10-12 12:00:00"),
        (4, "Планы & Идеи", "Перспективные идеи и roadmap проекта", "2026-10-12 13:00:00"),
    ]

    # Сопоставление заметок с категориями
    note_category_map = {
        1: 1,  # Архитектура Roomly -> Архитектура & Django
        2: 2,  # Паттерны ООП -> Python & ООП
        3: 3,  # Django CLI -> Окружение & CLI
        4: 4,  # Идеи расширения -> Планы & Идеи
    }

    # Сопоставление напоминаний с заметками (внешний ключ note_id)
    reminder_note_map = {
        1: 2,  # Сдать лабу по ООП -> заметка "Паттерны ООП"
        2: 1,  # Руководство по urls.py -> заметка "Архитектура Roomly"
        3: 1,  # HTML-шаблоны -> заметка "Архитектура Roomly"
        4: 2,  # Тесты сервисного слоя -> заметка "Паттерны ООП"
        5: 3,  # Django Models -> заметка "Django CLI"
        6: 3,  # venv и django -> заметка "Django CLI"
    }

    reminder_category_map = {
        1: 2,
        2: 1,
        3: 1,
        4: 2,
        5: 3,
        6: 3,
    }

    # 3. Подготавливаем заметки для пакетной вставки (executemany)
    notes_records = []
    for item in notes_raw:
        note_id = item["id"]
        user_id = 1 if note_id != 4 else 2
        category_id = note_category_map.get(note_id, 1)
        tags_str = ", ".join(item.get("tags", []))
        is_pinned = 1 if item.get("is_pinned") else 0
        notes_records.append((
            note_id,
            user_id,
            category_id,
            item["title"],
            item.get("content", ""),
            tags_str,
            is_pinned,
            item.get("created_at", "2026-10-18 10:00:00"),
            item.get("updated_at", "2026-10-18 14:00:00"),
        ))

    # 4. Подготавливаем напоминания для пакетной вставки (executemany)
    reminders_records = []
    for item in reminders_raw:
        rem_id = item["id"]
        user_id = 1 if rem_id % 2 != 0 else 2
        note_id = reminder_note_map.get(rem_id)
        cat_id = reminder_category_map.get(rem_id, 1)
        is_completed = 1 if item.get("is_completed") else 0
        reminders_records.append((
            rem_id,
            user_id,
            cat_id,
            note_id,
            item["title"],
            item.get("description", ""),
            item["due_date"],
            item.get("due_time"),
            item.get("priority", "medium"),
            is_completed,
            item.get("completed_at"),
            item.get("created_at", "2026-10-18 10:00:00"),
            item.get("updated_at", "2026-10-18 14:00:00"),
        ))

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM reminders;")
        cursor.execute("DELETE FROM notes;")
        cursor.execute("DELETE FROM categories;")
        cursor.execute("DELETE FROM users;")

        cursor.executemany(
            "INSERT INTO users (id, username, email, full_name, created_at) VALUES (?, ?, ?, ?, ?);",
            users_data,
        )
        print(f"-> Вставлено пользователей: {len(users_data)}")

        cursor.executemany(
            "INSERT INTO categories (id, name, description, created_at) VALUES (?, ?, ?, ?);",
            categories_data,
        )
        print(f"-> Вставлено категорий: {len(categories_data)}")

        cursor.executemany(
            "INSERT INTO notes (id, user_id, category_id, title, content, tags, is_pinned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);",
            notes_records,
        )
        print(f"-> Вставлено заметок: {len(notes_records)}")

        cursor.executemany(
            """
            INSERT INTO reminders (
                id, user_id, category_id, note_id, title, description,
                due_date, due_time, priority, is_completed, completed_at,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            reminders_records,
        )
        print(f"-> Вставлено напоминаний: {len(reminders_records)}")

        cursor.execute("SELECT COUNT(*) FROM users;")
        total_users = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM categories;")
        total_cats = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM notes;")
        total_notes = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM reminders;")
        total_rems = cursor.fetchone()[0]

    print("\n=== Проверка импорта успешно завершена ===")
    print(f"Users:      {total_users}")
    print(f"Categories: {total_cats}")
    print(f"Notes:      {total_notes}")
    print(f"Reminders:  {total_rems}")


if __name__ == "__main__":
    run_import()
