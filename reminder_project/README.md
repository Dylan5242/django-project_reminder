# Reminder — Веб-приложение заметок и напоминаний на Django ORM

Веб-приложение **Reminder** предназначено для структурирования персональных заметок, ведения задач и контроля сроков исполнения напоминаний. Проект разработан на базе фреймворка **Django** с использованием объектно-реляционного отображения (**Django ORM**), связей между моделями, расширенной панели администратора **Django Admin**, контекстных процессоров, вычисляемых полей базы данных (**GeneratedField**), человекочитаемых адресов (**slug**) и отладки SQL-запросов (**Django Debug Toolbar**).

Интерфейс приложения выполнен в строгом минималистичном стиле («белый лист»): чистый фон, высокая информативность, полное отсутствие эмодзи/смайликов и четко выделенные элементы управления (кнопки и бейджи).

---

## 1. Архитектура и структура проекта

```text
reminder_project/
├── backend/                  # Автономное ядро предметной области (OOP)
│   ├── entities.py           # Доменные сущности
│   ├── repository.py         # Репозитории
│   ├── service.py            # Сервисный слой
│   └── tests_backend.py      # Модульные тесты ядра
├── data/
│   ├── notes.json            # Исходные данные заметок (JSON)
│   └── reminders.json        # Исходные данные напоминаний (JSON)
├── notes_app/                # Основное Django-приложение
│   ├── management/
│   │   └── commands/
│   │       └── load_initial_data.py # Команда загрузки данных в ORM
│   ├── migrations/           # История миграций схемы и данных
│   │   ├── 0001_initial.py
│   │   ├── 0002_alter_category_description_alter_category_name_and_more.py
│   │   ├── 0003_note_slug_reminder_is_critical_reminder_status.py
│   │   ├── 0004_populate_slugs_and_statuses.py
│   │   └── 0005_alter_note_slug.py
│   ├── templates/
│   │   └── notes_app/        # Шаблоны представлений приложения
│   │       ├── note_detail.html
│   │       ├── notes_list.html
│   │       ├── reminder_search.html
│   │       ├── reminders_by_date.html
│   │       ├── reminders_list.html
│   │       ├── reminders_with_notes.html
│   │       └── statistics.html
│   ├── admin.py              # Продвинутая настройка Django Admin (Inlines, Actions, Filters)
│   ├── apps.py               # Конфигурация приложения с verbose_name
│   ├── context_processors.py # Глобальный контекстный процессор (site_name, счетчики)
│   ├── models.py             # ORM-модели: Category, Note, Reminder + ReminderManager
│   ├── tests.py              # 27 модульных и интеграционных тестов
│   ├── urls.py               # Маршрутизация приложения (включая slug-маршруты)
│   └── views.py              # Представления на базе Django ORM
├── reminder_project/         # Конфигурация проекта Django
│   ├── settings.py           # Настройки проекта, DDT, локализация ru-RU, контекстные процессоры
│   ├── urls.py               # Корневые маршруты URL + __debug__/
│   └── wsgi.py
├── templates/
│   ├── 404.html              # Информативная страница ошибки 404
│   └── base.html             # Базовый чистый шаблон («белый лист») с глобальными данными
├── manage.py                 # Утилита управления Django
├── setup.cfg                 # Конфигурация проверки стиля flake8
└── README.md                 # Документация проекта
```

---

## 2. Модели ORM, связи и вычисляемые поля

В приложении определены три ключевые модели предметной области:

### 1. `Category` (Категория)
* **Поля**:
  * `name` (`CharField(max_length=100, unique=True, help_text=...)`) — наименование категории;
  * `description` (`TextField(blank=True, help_text=...)`) — назначение категории;
  * `created_at` (`DateTimeField(auto_now_add=True)`).
* **Связи**: отношение *One-to-Many* к заметкам (`notes`) и напоминаниям (`reminders`).

### 2. `Note` (Заметка)
* **Поля**:
  * `user` (`ForeignKey(User, on_delete=CASCADE, related_name="notes")`) — привязка к автору;
  * `category` (`ForeignKey(Category, on_delete=SET_NULL, null=True, blank=True, related_name="notes")`) — категория заметки;
  * `title` (`CharField(max_length=200, help_text=...)`) — заголовок;
  * `content` (`TextField(blank=True, help_text=...)`) — содержимое;
  * `tags` (`CharField(max_length=200, blank=True, help_text=...)`) — теги через запятую;
  * `is_pinned` (`BooleanField(default=False, help_text=...)`) — флаг закрепления вверху;
  * `slug` (`SlugField(max_length=220, unique=True, editable=False)`) — уникальный текстовый идентификатор страницы на базе транслитерации (`unidecode`);
  * `created_at`, `updated_at` (`DateTimeField`).
* **Методы**:
  * `save()` — автоматическая транслитерация заголовка и генерация уникального слага (`slug`);
  * `get_absolute_url()` — канонический URL карточки заметки (`/notes/<slug>/`);
  * `tags_list` — список тегов;
  * `preview()` — краткий фрагмент текста.
* **Связи**: обратная связь к напоминаниям `reminders`.

### 3. `Reminder` (Напоминание)
* **Перечисления (TextChoices)**:
  * `Priority`: `LOW` (Низкий), `MEDIUM` (Средний), `HIGH` (Высокий), `CRITICAL` (Критический);
  * `Status`: `ACTIVE` (Активно), `COMPLETED` (Завершено), `CANCELLED` (Отменено).
* **Поля**:
  * `user` (`ForeignKey(User, on_delete=CASCADE, related_name="reminders")`) — владелец задачи;
  * `category` (`ForeignKey(Category, on_delete=SET_NULL, null=True, blank=True, related_name="reminders")`);
  * `note` (`ForeignKey(Note, on_delete=SET_NULL, null=True, blank=True, related_name="reminders")`) — привязка к заметке;
  * `title` (`CharField(max_length=200, help_text=...)`);
  * `description` (`TextField(blank=True, help_text=...)`);
  * `due_date` (`DateField(help_text=...)`) — срок исполнения;
  * `due_time` (`TimeField(null=True, blank=True, help_text=...)`);
  * `priority` (`CharField(choices=Priority.choices, default=Priority.MEDIUM)`);
  * `status` (`CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)`);
  * `is_critical` (`models.GeneratedField`) — **вычисляемое на уровне БД поле** (`db_persist=True`), рассчитываемое через `Case(When(priority='critical', then=True), default=False)`;
  * `is_completed` (`BooleanField(default=False)`) — флаг, автоматически синхронизируемый со статусом `COMPLETED`;
  * `created_at`, `updated_at` (`DateTimeField`).
* **Пользовательский менеджер и QuerySet (`ReminderManager`)**:
  * `.active()` — активные задачи;
  * `.completed()` — завершенные задачи;
  * `.cancelled()` — отмененные задачи;
  * `.for_date(selected_date)` — задачи на указанную дату;
  * `.overdue()` — активные задачи с истекшим сроком;
  * `.high_priority()` — задачи с высоким/критическим приоритетом.

---

## 3. Административная панель Django (Django Admin)

Административный интерфейс (`/admin/`) глубоко настроен в соответствии с требованиями ПР10:
* **Локализация**: интерфейс полностью переведен на русский язык (`ru-RU`, часовой пояс `Europe/Moscow`).
* **Связанные встроенные формы (`ReminderInline`)**: в карточке заметки и категории встроена таблица связанных напоминаний (`admin.TabularInline`, `extra=0`, `can_delete=False`).
* **Быстрое редактирование (`list_editable`)**:
  * В `NoteAdmin`: флаг `is_pinned` редактируется прямо в списке;
  * В `ReminderAdmin`: поле `status` редактируется прямо в списке.
* **Исключение проблемы N+1 (`list_select_related`)**:
  * В `ReminderAdmin` включен `list_select_related = ("category", "user", "note")`.
* **Вычисляемые агрегированные столбцы**:
  * В `CategoryAdmin` добавлены столбцы количества заметок и напоминаний с сортировкой через `@admin.display` и переопределение `get_queryset()`.
* **Навигация и автодополнение**:
  * Иерархия по датам: `date_hierarchy = "due_date"`;
  * Быстрый поиск в связанных выпадающих списках: `autocomplete_fields = ("category", "note", "user")`.
* **Массовые действия (Actions)**:
  * «Отметить выбранные напоминания как выполненные»;
  * «Вернуть выбранные напоминания в активные»;
  * «Установить высокий приоритет» (с системными уведомлениями `message_user`).
* **Просмотр на сайте (`view_on_site = True`)**: в карточке заметки доступна кнопка «Посмотреть на сайте», ведущая на публичный URL `/notes/<slug>/`.

---

## 4. Контекстный процессор (Context Processor)

В `notes_app/context_processors.py` реализован глобальный процессор `reminder_context`, зарегистрированный в `settings.TEMPLATES`:
* Автоматически передает во все шаблоны:
  * `site_name`: `"Reminder"`;
  * `global_notes_count`: актуальное число заметок в базе данных;
  * `global_active_reminders_count`: число активных задач.
* Значения сразу отображаются в шапке и кнопках навигации базового шаблона `base.html`.

---

## 5. Оптимизация запросов и Django Debug Toolbar

В проект встроен инструмент **Django Debug Toolbar**:
* Подключен в `settings.py` (`debug_toolbar`, `DebugToolbarMiddleware`, `INTERNAL_IPS = ["127.0.0.1"]`) и `urls.py` (`__debug__/`).
* **Замер оптимизации запросов (`CaptureQueriesContext`)**:
  * Запрос списка напоминаний без оптимизации связей: **13 SQL-запросов** (проблема N+1).
  * Запрос с применением `select_related('category', 'note', 'user')`: **1 объединенный SQL-запрос** с `LEFT OUTER JOIN`.

---

## 6. Развертывание и запуск проекта

### 1. Установка зависимостей
```bash
pip install django django-debug-toolbar unidecode flake8
```

### 2. Применение миграций базы данных
```bash
python manage.py migrate
```

### 3. Загрузка исходных данных через ORM
```bash
python manage.py load_initial_data
```

### 4. Вход в административную панель
* URL: `http://127.0.0.1:8000/admin/`
* Логин суперпользователя: `admin`
* Пароль: `admin12345`

### 5. Запуск сервера разработки
```bash
python manage.py runserver
```

---

## 7. Тестирование и контроль качества кода

### Запуск автоматизированных тестов Django (27 тестов)
```bash
python manage.py test
```
*Все 27 тестов выполняются успешно (OK), проверяя кастомный менеджер, статусы `TextChoices`, вычисляемое поле `GeneratedField`, транслитерацию и доступность страниц по `slug`, контекстный процессор, а также корректность обработки ошибок 404.*

### Запуск тестов ООП-ядра
```bash
python -m unittest backend/tests_backend.py
```

### Проверка стиля кода (flake8)
```bash
python -m flake8 notes_app
```
*Код полностью соответствует стандартам PEP8 (0 ошибок и 0 предупреждений).*
