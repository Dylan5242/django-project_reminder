# Reminder — Веб-приложение заметок и напоминаний на Django ORM

Веб-приложение **Reminder** предназначено для структурирования персональных заметок, ведения задач и контроля сроков исполнения напоминаний. Проект разработан на базе фреймворка **Django** с использованием объектно-реляционного отображения (**Django ORM**), связей между моделями, миграций, аналитических агрегаций и пагинации.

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
│   ├── migrations/
│   │   └── 0001_initial.py   # Исходная миграция моделей
│   ├── templates/
│   │   └── notes_app/        # Шаблоны представлений приложения
│   │       ├── note_detail.html
│   │       ├── notes_list.html
│   │       ├── reminder_search.html
│   │       ├── reminders_by_date.html
│   │       ├── reminders_list.html
│   │       ├── reminders_with_notes.html
│   │       └── statistics.html
│   ├── admin.py              # Регистрация моделей в Django Admin
│   ├── apps.py               # Конфигурация приложения
│   ├── models.py             # ORM-модели: Category, Note, Reminder
│   ├── tests.py              # Комплексный набор тестов ORM и представлений
│   ├── urls.py               # Маршрутизация приложения
│   └── views.py              # Представления на базе Django ORM
├── reminder_project/         # Конфигурация проекта Django
│   ├── settings.py           # Настройки проекта и подключение БД
│   ├── urls.py               # Корневые маршруты URL
│   └── wsgi.py
├── templates/
│   ├── 404.html              # Информативная страница ошибки 404
│   └── base.html             # Базовый чистый шаблон («белый лист»)
├── manage.py                 # Утилита управления Django
├── setup.cfg                 # Конфигурация проверки стиля flake8
└── README.md                 # Документация проекта
```

---

## 2. Модели ORM и связи

В приложении определены три ключевые модели предметной области с нормализованными внешними ключами:

### 1. `Category` (Категория)
* **Поля**:
  * `name` (`CharField(max_length=64, unique=True)`) — уникальное наименование категории;
  * `description` (`TextField(blank=True)`) — подробное описание назначения категории;
  * `created_at` (`DateTimeField(auto_now_add=True)`) — дата и время создания.
* **Связи**:
  * `notes` (обратная связь One-to-Many от `Note`);
  * `reminders` (обратная связь One-to-Many от `Reminder`).

### 2. `Note` (Заметка)
* **Поля**:
  * `user` (`ForeignKey(User, on_delete=CASCADE, related_name="notes")`) — привязка к автору;
  * `category` (`ForeignKey(Category, on_delete=PROTECT, related_name="notes")`) — категория заметки;
  * `title` (`CharField(max_length=128)`) — заголовок заметки;
  * `content` (`TextField()`) — полный текст заметки;
  * `tags` (`CharField(max_length=128, blank=True)`) — теги через запятую;
  * `is_pinned` (`BooleanField(default=False)`) — флаг закрепления вверху списка;
  * `created_at`, `updated_at` (`DateTimeField`) — временные метки.
* **Методы**:
  * `tags_list()` — список тегов без пробелов;
  * `preview(length=120)` — краткий фрагмент текста.
* **Связи**:
  * `reminders` (обратная связь One-to-Many от `Reminder`).

### 3. `Reminder` (Напоминание)
* **Поля**:
  * `user` (`ForeignKey(User, on_delete=CASCADE, related_name="reminders")`) — владелец задачи;
  * `category` (`ForeignKey(Category, on_delete=PROTECT, related_name="reminders")`) — категория;
  * `note` (`ForeignKey(Note, on_delete=SET_NULL, null=True, blank=True, related_name="reminders")`) — опционально связанная заметка;
  * `title` (`CharField(max_length=128)`) — наименование напоминания;
  * `description` (`TextField(blank=True)`) — детальные указания;
  * `due_date` (`DateField()`) — дата срока исполнения;
  * `due_time` (`TimeField(null=True, blank=True)`) — время срока исполнения;
  * `priority` (`CharField(choices=Priority.choices, default=Priority.MEDIUM)`) — приоритет (`low`, `medium`, `high`, `critical`);
  * `is_completed` (`BooleanField(default=False)`) — статус завершения;
  * `completed_at` (`DateTimeField(null=True, blank=True)`) — отметка о выполнении;
  * `created_at`, `updated_at` (`DateTimeField`).
* **Свойства**:
  * `priority_label` — русскоязычное обозначение приоритета;
  * `is_overdue` — индикатор просроченности для незавершенных задач.

---

## 3. Выполнение требований по запросам Django ORM (Таблица 1)

В проекте реализовано и проверено **18 различных ORM-выражений** (минимальное требование — не менее 15), охватывающих все обязательные направления:

| № | Направление | Мин. треб. | Факт | Реализация в проекте | Пример ORM-выражения |
|---|---|:---:|:---:|---|---|
| 1 | **Базовое получение данных** | 2 | 3 | Получение полных наборов и единичного объекта по ID | `Note.objects.all()`<br>`get_object_or_404(Note, id=note_id)`<br>`Reminder.objects.all()` |
| 2 | **Фильтрация** | 4 | 4 | По одному условию, по нескольким, по полю связанной модели и через `exclude()` | 1) `.filter(is_completed=False)`<br>2) `.filter(is_completed=False, priority=...)`<br>3) `.filter(category__name__icontains=...)`<br>4) `.exclude(priority=Reminder.Priority.LOW)` |
| 3 | **Поиск** | 2 | 2 | По строковому полю и по нескольким полям через `Q` | 1) `Note.objects.filter(title__icontains=q)`<br>2) `Note.objects.filter(Q(title__icontains=q) \| Q(content__icontains=q) \| Q(tags__icontains=q))` |
| 4 | **Сортировка** | 2 | 2 | По нескольким полям и по полю связанной модели с белым списком полей | 1) `Reminder.objects.order_by('due_date', 'due_time')`<br>2) `Reminder.objects.order_by('category__name', 'due_date')` |
| 5 | **Работа со связями** | 2 | 3 | Оптимизация `select_related` и обратные связи `reverse relation` | 1) `Reminder.objects.select_related('note', 'category', 'user')`<br>2) `note.reminders.select_related('category').all()`<br>3) `Category.objects.prefetch_related('notes', 'reminders')` |
| 6 | **Агрегирование и аннотирование** | 2 | 3 | Сводные показатели через `aggregate()` и групповой расчет через `annotate()` | 1) `Reminder.objects.aggregate(total=Count('id'), completed=Count('id', filter=Q(is_completed=True)))`<br>2) `Category.objects.annotate(notes_count=Count('notes', distinct=True), rem_count=Count('reminders', distinct=True))`<br>3) `Reminder.objects.values('priority').annotate(count=Count('id'))` |
| 7 | **Постраничный вывод** | 1 | 2 | Пагинация с безопасной навигацией через `Paginator` | 1) `Paginator(notes_qs, 4).get_page(page)` для заметок<br>2) `Paginator(reminders_qs, 5).get_page(page)` для напоминаний |

---

## 4. Развертывание и запуск проекта

### 1. Установка зависимостей
```bash
pip install django flake8
```

### 2. Применение миграций базы данных
```bash
python manage.py migrate
```

### 3. Загрузка исходных данных через ORM
Для наполнения базы данных начальными пользователями (`alex_dev`, `anna_student`), категориями, заметками и напоминаниями выполните специальную команду:
```bash
python manage.py load_initial_data
```

### 4. Создание учетной записи администратора (при необходимости)
```bash
python manage.py createsuperuser
```

### 5. Запуск сервера разработки
```bash
python manage.py runserver
```
Приложение будет доступно по адресу: `http://127.0.0.1:8000/`

---

## 5. Доступные веб-страницы

* `/` — Главный дашборд со сводной статистикой, закрепленными заметками и актуальными напоминаниями;
* `/notes/` — Каталог заметок с полнотекстовым поиском, фильтрацией по категориям, сортировкой и пагинацией;
* `/notes/<id>/` — Страница заметки с просмотром полного содержимого, метаданных и привязанных к ней напоминаний (обратная связь);
* `/reminders/` — Список задач с фильтрами («Все», «Активные», «Завершенные», «Важные» через `exclude`), индикатором просрочки и пагинацией;
* `/reminders/by-date/?date=YYYY-MM-DD` — Интерактивный ежедневник на выбранную дату;
* `/reminders/related/` — Демонстрация выборки связанных моделей через `select_related('note', 'category', 'user')`;
* `/search/?date=YYYY-MM-DD` — Параметризованный поиск напоминаний по дате исполнения;
* `/statistics/` — Аналитический центр: сводные агрегаты `Count`, статистика по категориям (`annotate`) и распределение по приоритетам;
* `/admin/` — Панель администратора Django с удобными фильтрами и поиском.

---

## 6. Тестирование и контроль качества кода

### Запуск тестов Django ORM (23 теста)
```bash
python manage.py test
```
*Все 23 теста успешно выполняются и проверяют корректность всех ORM-запросов, граничные условия и HTTP-ответы страниц.*

### Запуск тестов ООП-ядра
```bash
python -m unittest backend/tests_backend.py
```

### Проверка стиля кода (flake8)
```bash
python -m flake8 notes_app
```
*Код соответствует стандартам PEP8 (0 ошибок и предупреждений).*
