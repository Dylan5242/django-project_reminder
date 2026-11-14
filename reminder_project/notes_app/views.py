from django.shortcuts import render
from django.http import Http404, HttpResponse
from datetime import date, datetime
from backend.service import default_manager
from db.database import DB_PATH, get_db, init_db


def _ensure_sqlite_database() -> None:
    """Create the SQL database before a demonstration page queries it."""
    if not DB_PATH.exists():
        init_db()


def reminders_with_notes(request):
    """Display reminders together with their related notes and categories."""
    _ensure_sqlite_database()
    with get_db() as conn:
        reminders = conn.execute(
            """
            SELECT r.id, r.title, r.due_date, r.priority, r.is_completed,
                   n.title AS note_title, c.name AS category_name
            FROM reminders AS r
            LEFT JOIN notes AS n ON n.id = r.note_id
            LEFT JOIN categories AS c ON c.id = r.category_id
            ORDER BY r.due_date, r.due_time IS NULL, r.due_time;
            """
        ).fetchall()
    return render(request, "notes_app/reminders_with_notes.html", {"reminders": reminders})


def reminder_search(request):
    """Filter reminders by the date selected by the user."""
    _ensure_sqlite_database()
    raw_date = request.GET.get("date", "").strip()
    selected_date = None
    error = None
    reminders = []

    if raw_date:
        try:
            selected_date = datetime.strptime(raw_date, "%Y-%m-%d").date()
        except ValueError:
            error = "Введите дату в формате ГГГГ-ММ-ДД."
        else:
            with get_db() as conn:
                reminders = conn.execute(
                    """
                    SELECT id, title, description, due_date, due_time, priority,
                           is_completed
                    FROM reminders
                    WHERE due_date = ?
                    ORDER BY due_time IS NULL, due_time;
                    """,
                    (selected_date.isoformat(),),
                ).fetchall()

    return render(
        request,
        "notes_app/reminder_search.html",
        {
            "reminders": reminders,
            "selected_date": selected_date,
            "raw_date": raw_date,
            "error": error,
            "searched": bool(raw_date),
        },
    )


def statistics(request):
    """Display aggregate counts and grouped reminder statistics."""
    _ensure_sqlite_database()
    with get_db() as conn:
        counts = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM notes) AS total_notes,
                (SELECT COUNT(*) FROM reminders) AS total_reminders,
                (SELECT COUNT(*) FROM reminders WHERE is_completed = 1)
                    AS completed_reminders,
                (SELECT COUNT(*) FROM categories) AS total_categories;
            """
        ).fetchone()
        priority_stats = conn.execute(
            """
            SELECT priority, COUNT(*) AS reminders_count
            FROM reminders
            GROUP BY priority
            ORDER BY reminders_count DESC, priority;
            """
        ).fetchall()
        category_stats = conn.execute(
            """
            SELECT c.name, COUNT(n.id) AS notes_count
            FROM categories AS c
            LEFT JOIN notes AS n ON n.category_id = c.id
            GROUP BY c.id, c.name
            ORDER BY notes_count DESC, c.name;
            """
        ).fetchall()
    return render(
        request,
        "notes_app/statistics.html",
        {
            "counts": counts,
            "priority_stats": priority_stats,
            "category_stats": category_stats,
        },
    )


# 1. Список всех заметок
def notes_list(request):
    notes = default_manager.notes.list_notes()
    return render(request, "notes_app/notes_list.html", {"notes": notes})


# 2. Детальный просмотр заметки по числовому ID (<int:note_id>)
def note_detail(request, note_id: int):
    # Получение объекта по ID
    note = default_manager.notes.get_note_by_id(note_id)
    
    if note is None:
        raise Http404(f"Заметка с идентификатором {note_id} не найдена.")

    return render(request, "notes_app/note_detail.html", {"note": note})


# 3. Список всех напоминаний
def reminders_list(request):
    status = request.GET.get("status", "all")
    reminders = default_manager.reminders.list_reminders(status=status)
    return render(request, "notes_app/reminders_list.html", {"reminders": reminders})


# 4. Проверка дел на конкретную дату (сценарий из руководства)
def reminders_by_date(request):
    raw_date = request.GET.get("date")
    target_date = (
        datetime.strptime(raw_date, "%Y-%m-%d").date() if raw_date else date.today()
    )

    reminders = default_manager.reminders.get_reminders_on_date(target_date)

    return render(
        request,
        "notes_app/reminders_by_date.html",
        {
            "target_date": target_date,
            "reminders": reminders,
            "count": len(reminders),
            "is_free": len(reminders) == 0,
        },
    )


# ---------------------------------------------------------------------
# ДЕМОНСТРАЦИОННЫЕ ПРЕДСТАВЛЕНИЯ (по методичке: room_id / booking_id)
# ---------------------------------------------------------------------

# Имитация базы комнат (для буквального соответствия вопросу преподавателя)
MOCK_ROOMS = {
    101: {"id": 101, "name": "Стандартный одноместный", "price": 2500},
    102: {"id": 102, "name": "Улучшенный двухместный", "price": 4200},
    201: {"id": 201, "name": "Люкс с панорамным видом", "price": 7500},
}

# Имитация базы бронирований
MOCK_BOOKINGS = {
    1: {"id": 1, "room_id": 101, "guest": "Иван Иванов", "nights": 3},
    2: {"id": 2, "room_id": 201, "guest": "Анна Смирнова", "nights": 5},
}


def room_detail(request, room_id: int):
    """
    Демонстрационное представление получения комнаты по идентификатору (<int:room_id>).
    """
    room = MOCK_ROOMS.get(room_id)
    if room is None:
        raise Http404(f"Комната с номером/ID {room_id} не найдена.")
    
    html = f"""
    <div style='font-family: sans-serif; max-width: 600px; margin: 50px auto;'>
        <a href='/notes/'>&larr; Вернуться к проекту</a>
        <h1>Комната #{room['id']}: {room['name']}</h1>
        <p><strong>Стоимость:</strong> {room['price']} руб./ночь</p>
        <p style='color: green;'>Объект успешно найден по ID!</p>
    </div>
    """
    return HttpResponse(html)


def booking_detail(request, booking_id: int):
    """
    Демонстрационное представление получения бронирования по идентификатору (<int:booking_id>).
    """
    booking = MOCK_BOOKINGS.get(booking_id)
    if booking is None:
        raise Http404(f"Бронирование #{booking_id} не найдено.")
    
    html = f"""
    <div style='font-family: sans-serif; max-width: 600px; margin: 50px auto;'>
        <a href='/notes/'>&larr; Вернуться к проекту</a>
        <h1>Бронирование #{booking['id']}</h1>
        <p><strong>Гость:</strong> {booking['guest']}</p>
        <p><strong>Комната:</strong> #{booking['room_id']}</p>
        <p><strong>Количество ночей:</strong> {booking['nights']}</p>
        <p style='color: green;'>Бронирование успешно найдено!</p>
    </div>
    """
    return HttpResponse(html)


# Кастомный обработчик 404 ошибки
def custom_page_not_found(request, exception=None):
    """
    404 (DEBUG=False).
    """
    return render(
        request,
        "404.html",
        {"exception": str(exception) if exception else "Страница не найдена"},
        status=404,
    )
