"""
Представления приложения Reminder на базе классовых представлений Django (CBV),
примеси DataMixin, Django ORM и форм Django (Form/ModelForm).
"""

from datetime import date, datetime
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from .forms import NoteForm, ReminderFilterForm, ReminderForm
from .models import Category, Note, Reminder
from .utils import DataMixin


def _assign_owner(request, instance):
    """Назначает владельца объекта на стороне сервера по текущему пользователю."""
    if request.user.is_authenticated:
        instance.user = request.user
    else:
        default_user = User.objects.first()
        if default_user:
            instance.user = default_user


# ---------------------------------------------------------------------
# 1. ЗАМЕТКИ (NOTES — CBV + DataMixin)
# ---------------------------------------------------------------------

class NoteListView(DataMixin, ListView):
    """
    Список всех заметок на базе ListView и DataMixin:
    - поиск по нескольким текстовым полям (Q-объекты, icontains)
    - фильтрация по категории (filter)
    - безопасная сортировка (order_by по белому списку)
    - оптимизация связанных объектов (select_related)
    - постраничный вывод с сохранением GET-параметров фильтрации
    """

    model = Note
    template_name = "notes_app/notes_list.html"
    context_object_name = "notes"
    title = "Заметки"
    paginate_by = 4

    def get_queryset(self):
        self.search_query = self.request.GET.get("q", "").strip()
        self.category_id = self.request.GET.get("category", "").strip()
        self.sort_param = self.request.GET.get("sort", "").strip()

        queryset = Note.objects.select_related("category", "user").all()

        if self.search_query:
            queryset = queryset.filter(
                Q(title__icontains=self.search_query)
                | Q(content__icontains=self.search_query)
                | Q(tags__icontains=self.search_query)
            )

        if self.category_id.isdigit():
            queryset = queryset.filter(category_id=int(self.category_id))

        valid_sorts = {
            "title": ("title",),
            "-title": ("-title",),
            "date": ("-updated_at",),
            "pinned": ("-is_pinned", "-updated_at"),
        }
        order_fields = valid_sorts.get(self.sort_param, ("-is_pinned", "-updated_at"))
        return queryset.order_by(*order_fields)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_user_context(
            **context,
            categories=Category.objects.all(),
            search_query=self.search_query,
            selected_category=int(self.category_id) if self.category_id.isdigit() else None,
            selected_sort=self.sort_param,
        )


class NoteDetailView(DataMixin, DetailView):
    """
    Детальный просмотр заметки на базе DetailView и DataMixin.
    Поддерживает маршруты как по числовому ID (<int:note_id>), так и по slug (<slug:slug>).
    """

    model = Note
    template_name = "notes_app/note_detail.html"
    context_object_name = "note"
    pk_url_kwarg = "note_id"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        return Note.objects.select_related("category", "user")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        related_reminders = self.object.reminders.all().order_by("due_date")
        return self.get_user_context(
            **context,
            title=self.object.title,
            related_reminders=related_reminders,
        )


class NoteCreateView(DataMixin, CreateView):
    """
    Создание новой заметки на базе CreateView и существующей формы NoteForm.
    Назначает владельца заметки на стороне сервера.
    """

    model = Note
    form_class = NoteForm
    template_name = "notes_app/note_form.html"
    title = "Создание новой заметки"
    button_text = "Создать заметку"

    def form_valid(self, form):
        _assign_owner(self.request, form.instance)
        response = super().form_valid(form)
        messages.success(self.request, f'Заметка «{self.object.title}» успешно создана.')
        return response


class NoteUpdateView(DataMixin, UpdateView):
    """
    Редактирование существующей заметки на базе UpdateView и NoteForm.
    """

    model = Note
    form_class = NoteForm
    template_name = "notes_app/note_form.html"
    pk_url_kwarg = "note_id"
    context_object_name = "note"
    button_text = "Сохранить изменения"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_user_context(
            **context,
            title=f"Редактирование заметки: {self.object.title}",
        )

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Заметка «{self.object.title}» успешно обновлена.')
        return response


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
# 2. НАПОМИНАНИЯ (REMINDERS — CBV + DataMixin + POST-обработка)
# ---------------------------------------------------------------------

class ReminderListView(DataMixin, ListView):
    """
    Список напоминаний на базе ListView и DataMixin с формой фильтрации ReminderFilterForm:
    - валидация GET-параметров через form.is_valid()
    - безопасное извлечение проверенных значений через form.cleaned_data
    - фильтрация по дате, категории, статусу, приоритету и сортировка по белому списку
    - постраничный вывод с сохранением параметров фильтрации
    """

    model = Reminder
    template_name = "notes_app/reminders_list.html"
    context_object_name = "reminders"
    title = "Напоминания"
    paginate_by = 5

    def get_queryset(self):
        has_params = bool(self.request.GET)
        self.filter_form = ReminderFilterForm(self.request.GET if has_params else None)
        queryset = Reminder.objects.select_related("note", "category", "user").all()

        if has_params and self.filter_form.is_valid():
            date_val = self.filter_form.cleaned_data.get("date")
            category_val = self.filter_form.cleaned_data.get("category")
            status_val = self.filter_form.cleaned_data.get("status")
            priority_val = self.filter_form.cleaned_data.get("priority")
            sort_val = self.filter_form.cleaned_data.get("sort")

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
            return queryset.order_by(*order_fields)

        return queryset.order_by("is_completed", "due_date", "due_time")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_user_context(
            **context,
            filter_form=self.filter_form,
        )


class ReminderCreateView(DataMixin, CreateView):
    """
    Создание нового напоминания на базе CreateView и ReminderForm.
    Сохраняет серверную проверку срока исполнения и конфликтов расписания.
    """

    model = Reminder
    form_class = ReminderForm
    template_name = "notes_app/reminder_form.html"
    success_url = reverse_lazy("reminders_list")
    title = "Создание нового напоминания"
    button_text = "Создать напоминание"

    def get_initial(self):
        initial = super().get_initial()
        note_id = self.request.GET.get("note")
        if note_id and note_id.isdigit():
            initial["note"] = note_id
        return initial

    def form_valid(self, form):
        _assign_owner(self.request, form.instance)
        response = super().form_valid(form)
        messages.success(self.request, f'Напоминание «{self.object.title}» успешно создано.')
        return response


class ReminderUpdateView(DataMixin, UpdateView):
    """
    Редактирование существующего напоминания на базе UpdateView и ReminderForm.
    """

    model = Reminder
    form_class = ReminderForm
    template_name = "notes_app/reminder_form.html"
    pk_url_kwarg = "reminder_id"
    context_object_name = "reminder"
    success_url = reverse_lazy("reminders_list")
    button_text = "Сохранить изменения"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_user_context(
            **context,
            title=f"Редактирование напоминания: {self.object.title}",
        )

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Напоминание «{self.object.title}» успешно обновлено.')
        return response


@require_POST
def reminder_cancel(request, reminder_id: int):
    """
    Отмена напоминания с переводом статуса в CANCELLED (без удаления записи из БД).
    Защищено декоратором @require_POST (возвращает 405 Method Not Allowed при попытке GET-запроса).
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
    Поиск напоминаний по выбранной дате.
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
# 3. СТАТИСТИКА И АГРЕГАЦИЯ (CBV TemplateView + DataMixin)
# ---------------------------------------------------------------------

class StatisticsView(DataMixin, TemplateView):
    """
    Сводная аналитика проекта средствами Django ORM на базе TemplateView и DataMixin.
    """

    template_name = "notes_app/statistics.html"
    title = "Статистика"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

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

        category_stats = (
            Category.objects.annotate(
                notes_count=Count("notes", distinct=True),
                reminders_count=Count("reminders", distinct=True),
            )
            .order_by("-notes_count", "name")
        )

        priority_stats = (
            Reminder.objects.values("priority")
            .annotate(reminders_count=Count("id"))
            .order_by("-reminders_count")
        )

        return self.get_user_context(
            **context,
            counts=counts,
            category_stats=category_stats,
            priority_stats=priority_stats,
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
