"""
Пользовательские контекстные процессоры приложения Reminder.
Передают общие глобальные данные (название проекта, глобальные счетчики) во все шаблоны.
"""

from .models import Note, Reminder


def reminder_context(request):
    """
    Передает общие глобальные данные в шаблоны Reminder.
    - site_name: название приложения
    - global_active_reminders_count: количество активных напоминаний
    - global_notes_count: общее количество заметок
    """
    return {
        "site_name": "Reminder",
        "global_active_reminders_count": Reminder.objects.filter(is_completed=False).count(),
        "global_notes_count": Note.objects.count(),
    }
