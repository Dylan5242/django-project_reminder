"""
Модели данных приложения Reminder (Заметки и Напоминания).
Реализуют реляционную структуру данных с использованием Django ORM.
"""

from datetime import date
from django.contrib.auth.models import User
from django.db import models


class Category(models.Model):
    """Категория заметок и напоминаний."""

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Название",
    )
    description = models.TextField(
        blank=True,
        default="",
        verbose_name="Описание",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Note(models.Model):
    """Текстовая заметка."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="notes",
        null=True,
        blank=True,
        verbose_name="Пользователь",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notes",
        verbose_name="Категория",
    )
    title = models.CharField(
        max_length=200,
        verbose_name="Заголовок",
    )
    content = models.TextField(
        blank=True,
        default="",
        verbose_name="Содержимое",
    )
    tags = models.CharField(
        max_length=200,
        blank=True,
        default="",
        verbose_name="Теги",
    )
    is_pinned = models.BooleanField(
        default=False,
        verbose_name="Закреплена",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Дата обновления",
    )

    class Meta:
        verbose_name = "Заметка"
        verbose_name_plural = "Заметки"
        ordering = ["-is_pinned", "-updated_at"]

    def __str__(self):
        return self.title

    @property
    def tags_list(self):
        """Возвращает список тегов из строки, разделённой запятыми."""
        if not self.tags:
            return []
        return [t.strip().lstrip("#") for t in self.tags.split(",") if t.strip()]

    def preview(self, max_length: int = 120) -> str:
        """Краткое превью содержания для списков и карточек."""
        clean = " ".join(self.content.split())
        if len(clean) <= max_length:
            return clean
        return clean[:max_length].rstrip() + "..."


class Reminder(models.Model):
    """Напоминание о задаче или событии."""

    class Priority(models.TextChoices):
        LOW = "low", "Низкий"
        MEDIUM = "medium", "Средний"
        HIGH = "high", "Высокий"
        CRITICAL = "critical", "Критический"

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="reminders",
        null=True,
        blank=True,
        verbose_name="Пользователь",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reminders",
        verbose_name="Категория",
    )
    note = models.ForeignKey(
        Note,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reminders",
        verbose_name="Связанная заметка",
    )
    title = models.CharField(
        max_length=200,
        verbose_name="Название напоминания",
    )
    description = models.TextField(
        blank=True,
        default="",
        verbose_name="Описание",
    )
    due_date = models.DateField(
        verbose_name="Срок (дата)",
    )
    due_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name="Срок (время)",
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        verbose_name="Приоритет",
    )
    is_completed = models.BooleanField(
        default=False,
        verbose_name="Выполнено",
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Дата выполнения",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Дата обновления",
    )

    class Meta:
        verbose_name = "Напоминание"
        verbose_name_plural = "Напоминания"
        ordering = ["is_completed", "due_date", "due_time"]

    def __str__(self):
        return f"{self.title} ({self.due_date})"

    @property
    def priority_label(self) -> str:
        return self.get_priority_display()

    @property
    def is_overdue(self) -> bool:
        if self.is_completed:
            return False
        return self.due_date < date.today()
