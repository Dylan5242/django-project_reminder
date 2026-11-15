"""
Команда Django для загрузки начальных данных в базу данных через ORM.
Читает исходные JSON-файлы и наполняет модели Category, Note, Reminder, User.
"""

import json
from datetime import date, time
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from notes_app.models import Category, Note, Reminder


class Command(BaseCommand):
    help = "Загружает начальные данные в модели Django ORM из JSON-файлов"

    def handle(self, *args, **options):
        self.stdout.write("Начало импорта данных в Django ORM...")

        # 1. Пользователи
        user1, _ = User.objects.get_or_create(
            username="alex_dev",
            defaults={
                "email": "alex@example.com",
                "first_name": "Александр",
                "last_name": "Разработчик",
            },
        )
        user2, _ = User.objects.get_or_create(
            username="anna_student",
            defaults={
                "email": "anna@example.com",
                "first_name": "Анна",
                "last_name": "Смирнова",
            },
        )

        # 2. Категории
        categories_data = [
            ("Архитектура & Django", "Материалы по веб-разработке и Django"),
            ("Python & ООП", "Паттерны проектирования, классы и модульные тесты"),
            ("Окружение & CLI", "Настройка окружения, venv и консольные утилиты"),
            ("Планы & Идеи", "Перспективные идеи и roadmap проекта"),
        ]
        categories_map = {}
        for name, desc in categories_data:
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={"description": desc},
            )
            categories_map[name] = cat

        # 3. Поиск JSON-файлов
        base_dir = Path(__file__).resolve().parent.parent.parent.parent
        candidates_notes = [
            base_dir / "data" / "notes.json",
            base_dir.parent / "data" / "notes.json",
        ]
        notes_file = next((p for p in candidates_notes if p.exists()), None)

        candidates_reminders = [
            base_dir / "data" / "reminders.json",
            base_dir.parent / "data" / "reminders.json",
        ]
        reminders_file = next((p for p in candidates_reminders if p.exists()), None)

        if not notes_file or not reminders_file:
            self.stderr.write(self.style.ERROR("JSON файлы не найдены!"))
            return

        with open(notes_file, "r", encoding="utf-8") as f:
            notes_raw = json.load(f)

        with open(reminders_file, "r", encoding="utf-8") as f:
            reminders_raw = json.load(f)

        # Категории для заметок
        note_cat_names = {
            1: "Архитектура & Django",
            2: "Python & ООП",
            3: "Окружение & CLI",
            4: "Планы & Идеи",
            5: "Архитектура & Django",
        }

        notes_map = {}
        for item in notes_raw:
            nid = item.get("id")
            cat_name = note_cat_names.get(nid, "Архитектура & Django")
            category = categories_map.get(cat_name)
            tags_str = ", ".join(item.get("tags", []))

            note, _ = Note.objects.update_or_create(
                id=nid,
                defaults={
                    "user": user1,
                    "category": category,
                    "title": item.get("title", ""),
                    "content": item.get("content", ""),
                    "tags": tags_str,
                    "is_pinned": item.get("is_pinned", False),
                },
            )
            notes_map[nid] = note

        # Категории и заметки для напоминаний
        rem_cat_names = {
            1: "Python & ООП",
            2: "Архитектура & Django",
            3: "Архитектура & Django",
            4: "Python & ООП",
            5: "Окружение & CLI",
            6: "Планы & Идеи",
        }
        rem_note_ids = {
            1: 2,
            2: 1,
            3: 1,
            4: 2,
            5: 3,
            6: 4,
        }

        for item in reminders_raw:
            rid = item.get("id")
            cat_name = rem_cat_names.get(rid, "Архитектура & Django")
            category = categories_map.get(cat_name)
            related_note = notes_map.get(rem_note_ids.get(rid))

            raw_date = item.get("due_date")
            due_d = date.fromisoformat(raw_date) if raw_date else date.today()

            raw_time = item.get("due_time")
            due_t = time.fromisoformat(raw_time) if raw_time else None

            Reminder.objects.update_or_create(
                id=rid,
                defaults={
                    "user": user1 if rid % 2 != 0 else user2,
                    "category": category,
                    "note": related_note,
                    "title": item.get("title", ""),
                    "description": item.get("description", ""),
                    "due_date": due_d,
                    "due_time": due_t,
                    "priority": item.get("priority", "medium"),
                    "is_completed": item.get("is_completed", False),
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Успешно импортировано: {Category.objects.count()} категорий, "
                f"{Note.objects.count()} заметок, {Reminder.objects.count()} напоминаний."
            )
        )
