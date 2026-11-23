"""
Модели данных приложения Reminder (Заметки и Напоминания).
Реализуют реляционную структуру данных с использованием Django ORM.
"""

from datetime import date
from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from unidecode import unidecode


class Category(models.Model):
    """Категория заметок и напоминаний."""

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Название",
        help_text="Уникальное наименование категории (например: Работа, Учёба, Личное)",
    )
    description = models.TextField(
        blank=True,
        default="",
        verbose_name="Описание",
        help_text="Краткое пояснение назначения категории",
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
        help_text="Краткий и понятный заголовок заметки",
    )
    content = models.TextField(
        blank=True,
        default="",
        verbose_name="Содержимое",
        help_text="Полный текст заметки",
    )
    tags = models.CharField(
        max_length=200,
        blank=True,
        default="",
        verbose_name="Теги",
        help_text="Ключевые слова через запятую для быстрого поиска",
    )
    is_pinned = models.BooleanField(
        default=False,
        verbose_name="Закреплена",
        help_text="Отображать заметку вверху списка",
    )
    image = models.ImageField(
        upload_to="notes/",
        blank=True,
        null=True,
        verbose_name="Изображение",
        help_text="Прикрепить изображение к заметке",
    )
    slug = models.SlugField(
        max_length=220,
        unique=True,
        editable=False,
        verbose_name="URL-идентификатор",
        help_text="Уникальный текстовый идентификатор заметки для формирования адреса",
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

    def save(self, *args, **kwargs):
        """Автоматическое формирование транслитерированного slug при сохранении."""
        if not self.slug:
            transliterated = unidecode(self.title)
            base_slug = slugify(transliterated) or "note"
            if self.pk:
                self.slug = f"{base_slug}-{self.pk}"
            else:
                super().save(*args, **kwargs)
                self.slug = f"{base_slug}-{self.pk}"
                super().save(update_fields=["slug"])
                return
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        """Возвращает канонический URL карточки заметки по slug."""
        return reverse("note_detail_slug", kwargs={"slug": self.slug})


class ReminderQuerySet(models.QuerySet):
    """Набор методов QuerySet для работы с напоминаниями."""

    def active(self):
        """Возвращает только активные (незавершенные) напоминания."""
        return self.filter(status=self.model.Status.ACTIVE)

    def completed(self):
        """Возвращает только завершенные напоминания."""
        return self.filter(status=self.model.Status.COMPLETED)

    def cancelled(self):
        """Возвращает только отмененные напоминания."""
        return self.filter(status=self.model.Status.CANCELLED)

    def for_date(self, selected_date):
        """Возвращает напоминания на указанную дату."""
        return self.filter(due_date=selected_date)

    def overdue(self):
        """Возвращает просроченные напоминания."""
        return self.filter(status=self.model.Status.ACTIVE, due_date__lt=date.today())

    def high_priority(self):
        """Возвращает напоминания высокого и критического приоритета."""
        return self.filter(
            priority__in=[self.model.Priority.HIGH, self.model.Priority.CRITICAL]
        )


class ReminderManager(models.Manager.from_queryset(ReminderQuerySet)):
    """Менеджер модели Reminder с дополнительными методами QuerySet."""

    pass


class Reminder(models.Model):
    """Напоминание о задаче или событии."""

    objects = ReminderManager()

    class Priority(models.TextChoices):
        LOW = "low", "Низкий"
        MEDIUM = "medium", "Средний"
        HIGH = "high", "Высокий"
        CRITICAL = "critical", "Критический"

    class Status(models.TextChoices):
        ACTIVE = "active", "Активно"
        COMPLETED = "completed", "Завершено"
        CANCELLED = "cancelled", "Отменено"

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
        help_text="Краткое наименование задачи или напоминания",
    )
    description = models.TextField(
        blank=True,
        default="",
        verbose_name="Описание",
        help_text="Подробное описание или чек-лист",
    )
    due_date = models.DateField(
        verbose_name="Срок (дата)",
        help_text="Дата срока исполнения напоминания",
    )
    due_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name="Срок (время)",
        help_text="Время срабатывания напоминания (необязательно)",
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        verbose_name="Приоритет",
        help_text="Уровень важности напоминания",
    )
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name="Статус",
        help_text="Текущий статус жизненного цикла напоминания",
    )
    is_critical = models.GeneratedField(
        expression=models.Case(
            models.When(priority="critical", then=models.Value(True)),
            default=models.Value(False),
            output_field=models.BooleanField(),
        ),
        output_field=models.BooleanField(),
        db_persist=True,
        verbose_name="Критическая важность",
    )
    is_completed = models.BooleanField(
        default=False,
        verbose_name="Выполнено",
        help_text="Отметка о фактическом выполнении напоминания",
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
        if self.status != self.Status.ACTIVE:
            return False
        return self.due_date < date.today()

    def save(self, *args, **kwargs):
        if self.is_completed and self.status == self.Status.ACTIVE:
            self.status = self.Status.COMPLETED
        elif self.status == self.Status.COMPLETED:
            self.is_completed = True
        elif self.status in (self.Status.ACTIVE, self.Status.CANCELLED):
            self.is_completed = False
        super().save(*args, **kwargs)
