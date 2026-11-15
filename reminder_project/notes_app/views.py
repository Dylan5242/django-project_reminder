"""
Представления приложения Reminder на базе Django ORM.
Все запросы к данным переведены на методы QuerySet, фильтрацию, аннотирование и пагинацию.
"""

from datetime import date, datetime
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render

from .models import Category, Note, Reminder


# ---------------------------------------------------------------------
# 1. ЗАМЕТКИ (NOTES)
# ---------------------------------------------------------------------

def notes_list(request):
    """
    Список всех заметок с поддержкой:
    - поиска по нескольким текстовым полям (Q-объекты, icontains)
    - фильтрации по категории (filter)
    - безопасной сортировки (order_by)
    - оптимизации связанных объектов (select_related)
    - постраничной разбивки (Paginator)
    """
    search_query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()
    sort_param = request.GET.get("sort", "").strip()

    # 1.1 Базовое получение набора с оптимизацией связей
    queryset = Note.objects.select_related("category", "user").all()

    # 1.2 Поиск по текстовым полям (заголовок, содержимое, теги)
    if search_query:
        queryset = queryset.filter(
            Q(title__icontains=search_query)
            | Q(content__icontains=search_query)
            | Q(tags__icontains=search_query)
        )

    # 1.3 Фильтрация по связанной категории
    if category_id.isdigit():
        queryset = queryset.filter(category_id=int(category_id))

    # 1.4 Сортировка по заранее разрешенному белому списку
    valid_sorts = {
        "title": ("title",),
        "-title": ("-title",),
        "date": ("-updated_at",),
        "pinned": ("-is_pinned", "-updated_at"),
    }
    order_fields = valid_sorts.get(sort_param, ("-is_pinned", "-updated_at"))
    queryset = queryset.order_by(*order_fields)

    # 1.5 Постраничный вывод
    paginator = Paginator(queryset, 4)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    # Категории для фильтра
    categories = Category.objects.all()

    return render(
        request,
        "notes_app/notes_list.html",
        {
            "notes": page_obj,
            "page_obj": page_obj,
            "categories": categories,
            "search_query": search_query,
            "selected_category": int(category_id) if category_id.isdigit() else None,
            "selected_sort": sort_param,
            "total_count": queryset.count(),
        },
    )


def note_detail(request, note_id=None, slug=None):
    """
    Детальный просмотр заметки по числовому ID или текстовому slug.
    Демонстрирует получение объекта через get_object_or_404 и обращение к связанным напоминаниям.
    """
    qs = Note.objects.select_related("category", "user")
    if slug is not None:
        note = get_object_or_404(qs, slug=slug)
    else:
        note = get_object_or_404(qs, id=note_id)

    # 2.2 Получение связанных напоминаний через обратную связь (related_name='reminders')
    related_reminders = note.reminders.all().order_by("due_date")

    return render(
        request,
        "notes_app/note_detail.html",
        {
            "note": note,
            "related_reminders": related_reminders,
        },
    )


# ---------------------------------------------------------------------
# 2. НАПОМИНАНИЯ (REMINDERS)
# ---------------------------------------------------------------------

def reminders_list(request):
    """
    Список напоминаний с поддержкой:
    - фильтрации по статусу (активные / выполненные / важные через exclude)
    - фильтрации по категории
    - сортировки по полям модели и полям связанной модели
    - select_related для предотвращения проблем N+1
    - Paginator
    """
    status_filter = request.GET.get("status", "all").strip()
    category_id = request.GET.get("category", "").strip()
    sort_param = request.GET.get("sort", "").strip()

    # 3.1 Запрос со связанными объектами
    queryset = Reminder.objects.select_related("note", "category", "user").all()

    # 3.2 Фильтрация по статусу
    if status_filter == "active":
        # Фильтрация по одному условию
        queryset = queryset.filter(is_completed=False)
    elif status_filter == "completed":
        queryset = queryset.filter(is_completed=True)
    elif status_filter == "important":
        # Исключение записей с низким приоритетом с помощью exclude()
        queryset = queryset.exclude(priority=Reminder.Priority.LOW).filter(is_completed=False)

    # 3.3 Фильтрация по полю связанной модели
    if category_id.isdigit():
        queryset = queryset.filter(category_id=int(category_id))

    # 3.4 Сортировка по белому списку полей
    valid_sorts = {
        "date": ("due_date", "due_time"),
        "-date": ("-due_date", "-due_time"),
        "priority": ("-priority", "due_date"),
        "category": ("category__name", "due_date"),
    }
    order_fields = valid_sorts.get(sort_param, ("is_completed", "due_date", "due_time"))
    queryset = queryset.order_by(*order_fields)

    # 3.5 Постраничный вывод
    paginator = Paginator(queryset, 5)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.all()

    return render(
        request,
        "notes_app/reminders_list.html",
        {
            "reminders": page_obj,
            "page_obj": page_obj,
            "status_filter": status_filter,
            "categories": categories,
            "selected_category": int(category_id) if category_id.isdigit() else None,
            "selected_sort": sort_param,
        },
    )


def reminders_by_date(request):
    """
    Проверка запланированных напоминаний на конкретную дату.
    Демонстрирует точную фильтрацию по дате через ORM.
    """
    raw_date = request.GET.get("date", "").strip()
    if raw_date:
        try:
            target_date = datetime.strptime(raw_date, "%Y-%m-%d").date()
        except ValueError:
            target_date = date.today()
    else:
        target_date = date.today()

    # 4.1 Фильтрация по дате
    reminders = (
        Reminder.objects.filter(due_date=target_date)
        .select_related("category", "note")
        .order_by("due_time")
    )

    return render(
        request,
        "notes_app/reminders_by_date.html",
        {
            "target_date": target_date,
            "reminders": reminders,
            "count": reminders.count(),
            "is_free": not reminders.exists(),
        },
    )


def reminders_with_notes(request):
    """
    Отображение напоминаний вместе со связанными заметками и категориями.
    Использует select_related() вместо ручного SQL LEFT JOIN.
    """
    # 5.1 Работа со связями и сортировка по связанной модели
    reminders = (
        Reminder.objects.select_related("note", "category", "user")
        .order_by("category__name", "due_date", "due_time")
    )
    return render(
        request,
        "notes_app/reminders_with_notes.html",
        {"reminders": reminders},
    )


def reminder_search(request):
    """
    Поиск напоминаний по выбранной дате или строковому запросу.
    """
    raw_date = request.GET.get("date", "").strip()
    selected_date = None
    error = None
    reminders = []

    if raw_date:
        try:
            selected_date = datetime.strptime(raw_date, "%Y-%m-%d").date()
        except ValueError:
            error = "Введите дату в корректном формате (ГГГГ-ММ-ДД)."
        else:
            # 6.1 Фильтрация по дате через ORM
            reminders = (
                Reminder.objects.filter(due_date=selected_date)
                .select_related("category", "note")
                .order_by("due_time")
            )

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


# ---------------------------------------------------------------------
# 3. СТАТИСТИКА И АГРЕГАЦИЯ (AGGREGATE & ANNOTATE)
# ---------------------------------------------------------------------

def statistics(request):
    """
    Сводная аналитика проекта средствами Django ORM:
    - aggregate() для общих показателей (всего, выполнено, активно)
    - annotate() для подсчета связанных объектов по категориям
    - values() + annotate() для группировки напоминаний по приоритетам
    """
    # 7.1 Сводные показатели через aggregate()
    counts = Reminder.objects.aggregate(
        total_reminders=Count("id"),
        completed_reminders=Count("id", filter=Q(status=Reminder.Status.COMPLETED)),
        active_reminders=Count("id", filter=Q(status=Reminder.Status.ACTIVE)),
        cancelled_reminders=Count("id", filter=Q(status=Reminder.Status.CANCELLED)),
        critical_reminders=Count("id", filter=Q(is_critical=True)),
    )

    note_counts = Note.objects.aggregate(
        total_notes=Count("id"),
        pinned_notes=Count("id", filter=Q(is_pinned=True)),
    )

    counts["total_notes"] = note_counts["total_notes"]
    counts["pinned_notes"] = note_counts["pinned_notes"]
    counts["total_categories"] = Category.objects.count()

    # 7.2 Аннотирование категорий количеством заметок и напоминаний
    category_stats = (
        Category.objects.annotate(
            notes_count=Count("notes", distinct=True),
            reminders_count=Count("reminders", distinct=True),
        )
        .order_by("-notes_count", "name")
    )

    # 7.3 Группировка напоминаний по приоритетам через values() + annotate()
    priority_stats = (
        Reminder.objects.values("priority")
        .annotate(reminders_count=Count("id"))
        .order_by("-reminders_count")
    )

    return render(
        request,
        "notes_app/statistics.html",
        {
            "counts": counts,
            "category_stats": category_stats,
            "priority_stats": priority_stats,
        },
    )


# ---------------------------------------------------------------------
# 4. СОХРАНЕНИЕ СОВМЕСТИМОСТИ (ДЕМО-МАРШРУТЫ И 404)
# ---------------------------------------------------------------------

def room_detail(request, room_id: int):
    """Демонстрационный маршрут из методички."""
    return HttpResponse(
        f"<div style='font-family: sans-serif; max-width:600px; margin:40px auto;'>"
        f"<a href='/notes/'>&larr; Вернуться к списку заметок</a>"
        f"<h2>Демонстрация параметра ID #{room_id}</h2>"
        f"<p>Запрос успешно обработан Django.</p></div>"
    )


def booking_detail(request, booking_id: int):
    """Демонстрационный маршрут из методички."""
    return HttpResponse(
        f"<div style='font-family: sans-serif; max-width:600px; margin:40px auto;'>"
        f"<a href='/notes/'>&larr; Вернуться к списку заметок</a>"
        f"<h2>Демонстрация бронирования #{booking_id}</h2>"
        f"<p>Запрос успешно обработан Django.</p></div>"
    )


def custom_page_not_found(request, exception=None):
    """Кастомная страница 404 ошибки."""
    return render(
        request,
        "404.html",
        {"exception": str(exception) if exception else "Страница не найдена"},
        status=404,
    )
