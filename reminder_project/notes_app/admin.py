"""Настройка панели администратора для приложения Reminder."""

from django.contrib import admin
from .models import Category, Note, Reminder


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "created_at")
    search_fields = ("name", "description")


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "category", "user", "is_pinned", "updated_at")
    list_filter = ("is_pinned", "category", "created_at")
    search_fields = ("title", "content", "tags")
    list_editable = ("is_pinned",)


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "due_date",
        "due_time",
        "priority",
        "category",
        "is_completed",
    )
    list_filter = ("priority", "is_completed", "due_date", "category")
    search_fields = ("title", "description")
    list_editable = ("is_completed",)
