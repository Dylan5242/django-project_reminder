# Reminder

Веб-приложение заметок и напоминаний на Django ORM с развитой системой форм и загрузкой медиафайлов.

Подробная документация, руководство по установке, описание ORM-моделей, форм и чек-лист ПР11 находятся в папке `reminder_project/`:
👉 [reminder_project/README.md](./reminder_project/README.md)

### Быстрый старт:
```bash
cd reminder_project
pip install django django-debug-toolbar unidecode Pillow flake8
python manage.py migrate
python manage.py load_initial_data
python manage.py test notes_app
python manage.py runserver
```
