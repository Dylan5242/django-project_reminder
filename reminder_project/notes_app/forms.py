"""
Формы пользовательского ввода и фильтрации данных приложения Reminder.
Реализуют forms.Form для фильтрации и ModelForm для создания и редактирования объектов.
"""

from datetime import date
from django import forms
from django.core.exceptions import ValidationError
from .models import Category, Note, Reminder


class ReminderFilterForm(forms.Form):
    """
    Форма фильтрации списка напоминаний на основе forms.Form.
    Обрабатывает GET-параметры запроса с валидацией типов данных.
    """

    date = forms.DateField(
        required=False,
        label="Дата",
        widget=forms.DateInput(
            attrs={
                "type": "date",
                "class": "form-control",
            }
        ),
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        empty_label="Все категории",
        label="Категория",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    status = forms.ChoiceField(
        choices=[
            ("", "Все статусы"),
            (Reminder.Status.ACTIVE, "Активно"),
            (Reminder.Status.COMPLETED, "Завершено"),
            (Reminder.Status.CANCELLED, "Отменено"),
        ],
        required=False,
        label="Статус",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    priority = forms.ChoiceField(
        choices=[("", "Все приоритеты")] + list(Reminder.Priority.choices),
        required=False,
        label="Приоритет",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    sort = forms.ChoiceField(
        choices=[
            ("due_date", "По сроку исполнения"),
            ("priority", "По приоритету"),
            ("title", "По названию"),
        ],
        required=False,
        label="Сортировка",
        widget=forms.Select(attrs={"class": "form-control"}),
    )


class NoteForm(forms.ModelForm):
    """
    Форма создания и редактирования заметки на основе ModelForm.
    Поддерживает загрузку файлов/изображений (ImageField).
    """

    class Meta:
        model = Note
        fields = ["title", "category", "content", "tags", "is_pinned", "image"]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Введите заголовок заметки",
                }
            ),
            "category": forms.Select(attrs={"class": "form-control"}),
            "content": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 6,
                    "placeholder": "Введите текст заметки...",
                }
            ),
            "tags": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "работа, проект, важное (через запятую)",
                }
            ),
            "is_pinned": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "image": forms.FileInput(
                attrs={
                    "class": "form-control",
                    "accept": "image/*",
                }
            ),
        }
        labels = {
            "title": "Заголовок заметки",
            "category": "Категория",
            "content": "Содержимое",
            "tags": "Теги (через запятую)",
            "is_pinned": "Закрепить вверху списка",
            "image": "Изображение (файл)",
        }
        help_texts = {
            "title": "Не менее 3 символов.",
            "tags": "Ключевые слова для быстрого поиска, разделённые запятыми.",
            "image": "Прикрепите изображение к заметке (не более 5 МБ).",
        }

    def clean_title(self):
        """Проверка заголовка заметки."""
        title = self.cleaned_data.get("title", "").strip()
        if len(title) < 3:
            raise ValidationError(
                "Заголовок заметки должен содержать не менее 3 символов."
            )
        return title

    def clean_image(self):
        """Проверка размера загружаемого изображения."""
        image = self.cleaned_data.get("image")
        if image and hasattr(image, "size"):
            max_size = 5 * 1024 * 1024  # 5 MB
            if image.size > max_size:
                raise ValidationError(
                    "Размер файла изображения не должен превышать 5 МБ."
                )
        return image


class ReminderForm(forms.ModelForm):
    """
    Форма создания и редактирования напоминания на основе ModelForm.
    Включает валидацию срока исполнения и проверку на конфликты расписания.
    """

    class Meta:
        model = Reminder
        fields = [
            "title",
            "category",
            "note",
            "due_date",
            "due_time",
            "priority",
            "description",
        ]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Краткое наименование задачи",
                }
            ),
            "category": forms.Select(attrs={"class": "form-control"}),
            "note": forms.Select(attrs={"class": "form-control"}),
            "due_date": forms.DateInput(
                attrs={
                    "type": "date",
                    "class": "form-control",
                }
            ),
            "due_time": forms.TimeInput(
                attrs={
                    "type": "time",
                    "class": "form-control",
                }
            ),
            "priority": forms.Select(attrs={"class": "form-control"}),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Дополнительные сведения...",
                }
            ),
        }
        labels = {
            "title": "Название напоминания",
            "category": "Категория",
            "note": "Связанная заметка",
            "due_date": "Срок (дата)",
            "due_time": "Срок (время)",
            "priority": "Приоритет",
            "description": "Описание",
        }
        help_texts = {
            "title": "Краткое наименование напоминания (не менее 3 символов).",
            "due_date": "Дата срока исполнения (не может быть в прошлом для новых напоминаний).",
            "due_time": "Необязательное время напоминания (ЧЧ:ММ).",
        }

    def clean_title(self):
        """Проверка наименования напоминания."""
        title = self.cleaned_data.get("title", "").strip()
        if len(title) < 3:
            raise ValidationError(
                "Название напоминания должно содержать не менее 3 символов."
            )
        return title

    def clean_due_date(self):
        """Проверка даты напоминания: дата не может быть в прошлом."""
        due_date = self.cleaned_data.get("due_date")
        if due_date:
            today = date.today()
            # Проверяем дату в прошлом только для новых напоминаний
            # или если дата была изменена пользователем на прошедшую
            if not self.instance.pk and due_date < today:
                raise ValidationError(
                    "Срок исполнения напоминания не может быть в прошлом."
                )
            if self.instance.pk and due_date < today and self.instance.due_date >= today:
                raise ValidationError(
                    "Нельзя перенести активное напоминание на прошедшую дату."
                )
        return due_date

    def clean(self):
        """
        Комплексная проверка взаимосвязанных полей:
        проверка отсутствия конфликтующего активного напоминания
        с одинаковым названием и датой/временем.
        Исключает текущий объект при редактировании.
        """
        cleaned_data = super().clean()
        title = cleaned_data.get("title")
        due_date = cleaned_data.get("due_date")
        due_time = cleaned_data.get("due_time")

        if title and due_date:
            # Ищем активные напоминания с таким же названием и датой/временем
            conflicts = Reminder.objects.filter(
                title__iexact=title,
                due_date=due_date,
                due_time=due_time,
                status=Reminder.Status.ACTIVE,
            )
            # При редактировании исключаем текущий объект из проверки
            if self.instance and self.instance.pk:
                conflicts = conflicts.exclude(pk=self.instance.pk)

            if conflicts.exists():
                raise ValidationError(
                    "Активное напоминание с таким названием на выбранную дату "
                    "и время уже существует. Укажите другое время или "
                    "отредактируйте существующее напоминание."
                )

        return cleaned_data
