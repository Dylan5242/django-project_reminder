"""
Настройка панели администратора для приложения Reminder.
Реализует расширенное администрирование моделей Category, Note, Reminder:
- фильтрация, поиск, сортировка, постраничный вывод;
- редактирование полей прямо в списке (list_editable);
- оптимизация связанных запросов (list_select_related);
- встроенные формы связанных объектов (TabularInline);
- навигация по датам (date_hierarchy) и автодополнение (autocomplete_fields);
- пользовательские массовые действия (actions);
- вычисляемые столбцы со сводными показателями (annotate в get_queryset).
"""

from django.contrib import admin, messages
from django.db.models import Count
from .models import Category, Note, Reminder


class ReminderInline(admin.TabularInline):
    """Встроенная таблица напоминаний в карточках заметки и категории."""

    model = Reminder
    fields = ("title", "due_date", "due_time", "priority", "is_completed")
    extra = 0
    can_delete = False
    show_change_link = True


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Административный интерфейс категорий."""

    list_display = (
        "id",
        "name",
        "notes_count",
        "reminders_count",
        "created_at",
    )
    list_display_links = ("name",)
    search_fields = ("name", "description")
    ordering = ("name",)
    list_per_page = 20
    readonly_fields = ("id", "created_at")
    inlines = (ReminderInline,)

    def get_queryset(self, request):
        """Аннотирует категории количеством связанных заметок и напоминаний."""
        qs = super().get_queryset(request)
        return qs.annotate(
            _notes_count=Count("notes", distinct=True),
            _reminders_count=Count("reminders", distinct=True),
        )

    @admin.display(description="Заметок", ordering="_notes_count")
    def notes_count(self, obj):
        return obj._notes_count

    @admin.display(description="Напоминаний", ordering="_reminders_count")
    def reminders_count(self, obj):
        return obj._reminders_count


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    """Административный интерфейс заметок."""

    list_display = (
        "id",
        "title",
        "category",
        "user",
        "is_pinned",
        "created_at",
        "updated_at",
    )
    list_display_links = ("title",)
    list_editable = ("is_pinned",)
    list_filter = ("is_pinned", "category", "created_at")
    search_fields = ("title", "content", "tags", "user__username")
    autocomplete_fields = ("category", "user")
    ordering = ("-is_pinned", "-updated_at")
    list_per_page = 20
    readonly_fields = ("id", "slug", "created_at", "updated_at")
    view_on_site = True
    inlines = (ReminderInline,)


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    """Административный интерфейс напоминаний."""

    list_display = (
        "id",
        "title",
        "due_date",
        "due_time",
        "priority",
        "is_critical",
        "status",
        "category",
        "user",
    )
    list_display_links = ("id", "title")
    list_editable = ("status",)
    list_filter = ("status", "priority", "due_date", "category")
    search_fields = (
        "title",
        "description",
        "category__name",
        "note__title",
        "user__username",
    )
    list_select_related = ("category", "user", "note")
    date_hierarchy = "due_date"
    autocomplete_fields = ("category", "note", "user")
    ordering = ("status", "due_date", "due_time")
    list_per_page = 20
    readonly_fields = ("id", "is_critical", "created_at", "updated_at")
    actions = (
        "mark_as_completed",
        "mark_as_active",
        "set_high_priority",
    )

    @admin.action(description="Отметить выбранные напоминания как выполненные")
    def mark_as_completed(self, request, queryset):
        count = queryset.update(
            status=Reminder.Status.COMPLETED,
            is_completed=True,
        )
        self.message_user(
            request,
            f"Отмечено как выполненные: {count} напоминаний.",
            messages.SUCCESS,
        )

    @admin.action(description="Вернуть выбранные напоминания в активные")
    def mark_as_active(self, request, queryset):
        count = queryset.update(
            status=Reminder.Status.ACTIVE,
            is_completed=False,
        )
        self.message_user(
            request,
            f"Возвращено в активные: {count} напоминаний.",
            messages.SUCCESS,
        )

    @admin.action(description="Установить высокий приоритет")
    def set_high_priority(self, request, queryset):
        count = queryset.update(priority=Reminder.Priority.HIGH)
        self.message_user(
            request,
            f"Установлен высокий приоритет для {count} напоминаний.",
            messages.SUCCESS,
        )
