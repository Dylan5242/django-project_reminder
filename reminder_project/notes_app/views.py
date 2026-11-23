"""
Представления приложения Reminder на базе Django ORM и форм Django.
Все запросы переведены на методы QuerySet, фильтрацию, аннотирование и формы (Form/ModelForm).
"""

from datetime import date, datetime
from django.contrib import messages
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import NoteForm, ReminderFilterForm, ReminderForm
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


def note_create(request):
    """
    Создание новой заметки через ModelForm:
    - GET: отображение пустой формы
    - POST: валидация, сохранение объекта, загрузка файла (multipart/form-data)
    """
    if request.method == "POST":
        form = NoteForm(request.POST, request.FILES)
        if form.is_valid():
            note = form.save(commit=False)
            if request.user.is_authenticated:
                note.user = request.user
            else:
                default_user = User.objects.first()
                if default_user:
                    note.user = default_user
            note.save()
            messages.success(request, f'Заметка «{note.title}» успешно создана.')
            return redirect(note.get_absolute_url())
    else:
        form = NoteForm()

    return render(
        request,
        "notes_app/note_form.html",
        {
            "form": form,
            "title": "Создание новой заметки",
            "button_text": "Создать заметку",
        },
    )


def note_update(request, note_id: int):
    """
    Редактирование существующей заметки через ModelForm (instance=note):
    - GET: предзаполнение формы данными существующего объекта
    - POST: валидация и сохранение изменений
    """
    note = get_object_or_404(Note, id=note_id)

    if request.method == "POST":
        form = NoteForm(request.POST, request.FILES, instance=note)
        if form.is_valid():
            form.save()
            messages.success(request, f'Заметка «{note.title}» успешно обновлена.')
            return redirect(note.get_absolute_url())
    else:
        form = NoteForm(instance=note)

    return render(
        request,
        "notes_app/note_form.html",
        {
            "form": form,
            "note": note,
            "title": f"Редактирование заметки: {note.title}",
            "button_text": "Сохранить изменения",
        },
    )


@require_POST
def note_delete(request, note_id: int):
    """
    Удаление заметки по запросу методом POST (защита от случайного удаления через GET).
    """
    note = get_object_or_404(Note, id=note_id)
    title = note.title
    note.delete()
    messages.success(request, f'Заметка «{title}» успешно удалена.')
    return redirect("notes_list")


# ---------------------------------------------------------------------
# 2. НАПОМИНАНИЯ (REMINDERS)
# ---------------------------------------------------------------------

def reminders_list(request):
    """
    Список напоминаний с поддержкой формы фильтрации ReminderFilterForm (forms.Form):
    - валидация GET-параметров через form.is_valid()
    - безопасное извлечение проверенных значений через form.cleaned_data
    - фильтрация по дате, категории, статусу, приоритету
    - сортировка по белому списку
    - постраничный вывод (Paginator)
    """
    has_params = bool(request.GET)
    filter_form = ReminderFilterForm(request.GET if has_params else None)
    queryset = Reminder.objects.select_related("note", "category", "user").all()

    if has_params and filter_form.is_valid():
        date_val = filter_form.cleaned_data.get("date")
        category_val = filter_form.cleaned_data.get("category")
        status_val = filter_form.cleaned_data.get("status")
        priority_val = filter_form.cleaned_data.get("priority")
        sort_val = filter_form.cleaned_data.get("sort")

        if date_val:
            queryset = queryset.filter(due_date=date_val)
        if category_val:
            queryset = queryset.filter(category=category_val)
        if status_val:
            queryset = queryset.filter(status=status_val)
        if priority_val:
            queryset = queryset.filter(priority=priority_val)

        valid_sorts = {
            "due_date": ("is_completed", "due_date", "due_time"),
            "priority": ("-priority", "due_date"),
            "title": ("title", "due_date"),
        }
        order_fields = valid_sorts.get(sort_val, ("is_completed", "due_date", "due_time"))
        queryset = queryset.order_by(*order_fields)
    else:
        # При пустом запросе или некорректных GET-параметрах возвращается базовый порядок
        queryset = queryset.order_by("is_completed", "due_date", "due_time")

    paginator = Paginator(queryset, 5)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "notes_app/reminders_list.html",
        {
            "reminders": page_obj,
            "page_obj": page_obj,
            "filter_form": filter_form,
            "total_count": queryset.count(),
        },
    )


def reminder_create(request):
    """
    Создание нового напоминания через ModelForm:
    - GET: пустая форма
    - POST: валидация срока исполнения и проверка на конфликты расписания
    """
    if request.method == "POST":
        form = ReminderForm(request.POST)
        if form.is_valid():
            reminder = form.save(commit=False)
            if request.user.is_authenticated:
                reminder.user = request.user
            else:
                default_user = User.objects.first()
                if default_user:
                    reminder.user = default_user
            reminder.save()
            messages.success(request, f'Напоминание «{reminder.title}» успешно создано.')
            return redirect("reminders_list")
    else:
        initial = {}
        note_id = request.GET.get("note")
        if note_id and note_id.isdigit():
            initial["note"] = note_id
        form = ReminderForm(initial=initial)

    return render(
        request,
        "notes_app/reminder_form.html",
        {
            "form": form,
            "title": "Создание нового напоминания",
            "button_text": "Создать напоминание",
        },
    )


def reminder_update(request, reminder_id: int):
    """
    Редактирование существующего напоминания через ModelForm:
    - предзаполнение формы данными напоминания
    - исключение текущего напоминания из проверки конфликтов (exclude(pk=instance.pk))
    """
    reminder = get_object_or_404(Reminder, id=reminder_id)

    if request.method == "POST":
        form = ReminderForm(request.POST, instance=reminder)
        if form.is_valid():
            form.save()
            messages.success(request, f'Напоминание «{reminder.title}» успешно обновлено.')
            return redirect("reminders_list")
    else:
        form = ReminderForm(instance=reminder)

    return render(
        request,
        "notes_app/reminder_form.html",
        {
            "form": form,
            "reminder": reminder,
            "title": f"Редактирование напоминания: {reminder.title}",
            "button_text": "Сохранить изменения",
        },
    )


@require_POST
def reminder_cancel(request, reminder_id: int):
    """
    Отмена напоминания с переводом статуса в CANCELLED.
    Защищено декоратором @require_POST (возвращает 405 Method Not Allowed при попытке GET-запроса).
    Отменённые напоминания освобождают время и не блокируют создание новых.
    """
    reminder = get_object_or_404(Reminder, id=reminder_id)
    reminder.status = Reminder.Status.CANCELLED
    reminder.is_completed = False
    reminder.save()
    messages.info(request, f'Напоминание «{reminder.title}» отменено.')
    return redirect("reminders_list")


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
