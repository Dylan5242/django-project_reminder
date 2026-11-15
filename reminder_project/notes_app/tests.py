"""
Модульные и интеграционные тесты для Django ORM моделей и представлений Reminder.
Проверяют базовые запросы, фильтрацию, поиск, сортировку, связи, агрегаты и пагинацию.
"""

from datetime import date, time
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.test import Client, TestCase

from .models import Category, Note, Reminder


class ReminderORMTestCase(TestCase):
    def setUp(self):
        self.client = Client()

        # Создание тестовых данных
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="password123",
        )
        self.cat_work = Category.objects.create(
            name="Работа & Проекты",
            description="Рабочие задачи",
        )
        self.cat_study = Category.objects.create(
            name="Учёба & Практикум",
            description="Учебные материалы",
        )

        self.note1 = Note.objects.create(
            user=self.user,
            category=self.cat_study,
            title="Django ORM и миграции",
            content="Изучение моделей, миграций и запросов QuerySet.",
            tags="django, orm, python",
            is_pinned=True,
        )
        self.note2 = Note.objects.create(
            user=self.user,
            category=self.cat_work,
            title="Архитектура сервиса",
            content="Проектирование чистого кода и реляционной схемы.",
            tags="architecture, backend",
            is_pinned=False,
        )

        self.rem1 = Reminder.objects.create(
            user=self.user,
            category=self.cat_study,
            note=self.note1,
            title="Сдать практическую по ORM",
            description="Проверить все 15 выражений ORM.",
            due_date=date(2026, 11, 20),
            due_time=time(18, 0),
            priority=Reminder.Priority.HIGH,
            is_completed=False,
        )
        self.rem2 = Reminder.objects.create(
            user=self.user,
            category=self.cat_study,
            note=self.note1,
            title="Повторить теорию SQL и реляций",
            description="Подготовиться к защите практической работы.",
            due_date=date(2026, 11, 20),
            due_time=time(12, 0),
            priority=Reminder.Priority.MEDIUM,
            is_completed=True,
        )
        self.rem3 = Reminder.objects.create(
            user=self.user,
            category=self.cat_work,
            note=self.note2,
            title="Запустить рефакторинг представлений",
            description="Удалить сырые SQL запросы.",
            due_date=date(2026, 11, 25),
            priority=Reminder.Priority.CRITICAL,
            is_completed=False,
        )
        self.rem4 = Reminder.objects.create(
            user=self.user,
            category=self.cat_work,
            note=self.note2,
            title="Простая рутинная задача",
            description="Низкий приоритет.",
            due_date=date(2026, 11, 28),
            priority=Reminder.Priority.LOW,
            is_completed=False,
        )

    # 1. Базовое получение данных
    def test_basic_data_retrieval(self):
        """Проверка получения набора и отдельного объекта."""
        all_notes = Note.objects.all()
        self.assertEqual(all_notes.count(), 2)

        single_note = Note.objects.get(id=self.note1.id)
        self.assertEqual(single_note.title, "Django ORM и миграции")

    # 2. Фильтрация и exclude
    def test_filtering_and_exclude(self):
        """Проверка фильтрации по условиям, полям связей и exclude()."""
        # По одному условию
        active = Reminder.objects.filter(is_completed=False)
        self.assertEqual(active.count(), 3)

        # По нескольким условиям
        critical_active = Reminder.objects.filter(
            is_completed=False, priority=Reminder.Priority.CRITICAL
        )
        self.assertEqual(critical_active.count(), 1)

        # По полю связанной модели
        study_reminders = Reminder.objects.filter(category__name__icontains="Учёба")
        self.assertEqual(study_reminders.count(), 2)

        # Исключение через exclude()
        non_low = Reminder.objects.exclude(priority=Reminder.Priority.LOW)
        self.assertEqual(non_low.count(), 3)

    # 3. Поиск
    def test_search_queries(self):
        """Проверка строкового поиска и поиска по нескольким полям."""
        # Поиск по одному полю
        search_single = Note.objects.filter(title__icontains="ORM")
        self.assertEqual(search_single.count(), 1)

        # Поиск по нескольким полям через Q
        q = "сервис"
        search_multi = Note.objects.filter(
            Q(title__icontains=q) | Q(content__icontains=q) | Q(tags__icontains=q)
        )
        self.assertEqual(search_multi.count(), 1)

    # 4. Сортировка
    def test_sorting_queries(self):
        """Проверка сортировки по одному полю и полю связанной модели."""
        by_date = list(
            Reminder.objects.order_by("due_date", "due_time").values_list("id", flat=True)
        )
        self.assertEqual(by_date[:2], [self.rem2.id, self.rem1.id])

        by_cat_name = list(
            Reminder.objects.order_by("category__name", "due_date").values_list("id", flat=True)
        )
        self.assertEqual(len(by_cat_name), 4)

    # 5. Связи и select_related
    def test_relationships_and_select_related(self):
        """Проверка оптимизации select_related и доступа к связанным моделям."""
        reminders = Reminder.objects.select_related("note", "category", "user").all()
        for r in reminders:
            self.assertIsNotNone(r.category.name)
            if r.note:
                self.assertIsNotNone(r.note.title)

        # Обратная связь
        related = self.note1.reminders.all()
        self.assertEqual(related.count(), 2)

    # 6. Агрегирование и аннотирование
    def test_aggregates_and_annotations(self):
        """Проверка aggregate() и annotate()."""
        totals = Reminder.objects.aggregate(
            total=Count("id"),
            completed=Count("id", filter=Q(is_completed=True)),
            active=Count("id", filter=Q(is_completed=False)),
        )
        self.assertEqual(totals["total"], 4)
        self.assertEqual(totals["completed"], 1)
        self.assertEqual(totals["active"], 3)

        cat_annotated = Category.objects.annotate(
            rem_count=Count("reminders")
        ).order_by("-rem_count")
        for cat in cat_annotated:
            self.assertGreaterEqual(cat.rem_count, 2)

    # 7. Постраничный вывод (Paginator)
    def test_pagination(self):
        """Проверка пагинации."""
        paginator = Paginator(Reminder.objects.all(), 2)
        self.assertEqual(paginator.num_pages, 2)
        page1 = paginator.get_page(1)
        self.assertEqual(len(page1), 2)
        self.assertTrue(page1.has_next())

    # 8. Проверка веб-представлений
    def test_views_status_codes(self):
        """Проверка ответов всех страниц веб-интерфейса."""
        urls = [
            "/",
            "/notes/",
            f"/notes/{self.note1.id}/",
            "/reminders/",
            "/reminders/by-date/?date=2026-11-20",
            "/reminders/related/",
            "/search/?date=2026-11-20",
            "/statistics/",
        ]
        for url in urls:
            response = self.client.get(url)
            self.assertEqual(
                response.status_code, 200, f"URL {url} returned {response.status_code}"
            )

    def test_404_view(self):
        """Проверка 404 для несуществующей заметки."""
        response = self.client.get("/notes/99999/")
        self.assertEqual(response.status_code, 404)

    # 9. Проверка возможностей ПР10
    def test_reminder_custom_queryset_and_manager(self):
        """Проверка методов пользовательского QuerySet и менеджера Reminder."""
        self.assertEqual(Reminder.objects.active().count(), 3)
        self.assertEqual(Reminder.objects.completed().count(), 1)
        self.assertEqual(Reminder.objects.for_date(date(2026, 11, 20)).count(), 2)
        self.assertEqual(Reminder.objects.high_priority().count(), 2)

    def test_generated_field_is_critical(self):
        """Проверка работы вычисляемого поля GeneratedField на уровне БД."""
        self.rem3.refresh_from_db()
        self.rem1.refresh_from_db()
        self.assertTrue(self.rem3.is_critical)
        self.assertFalse(self.rem1.is_critical)

    def test_note_slug_and_get_absolute_url(self):
        """Проверка генерации slug, get_absolute_url и маршрутизации по slug."""
        self.assertTrue(self.note1.slug.startswith("django-orm-i-migratsii"))
        expected_url = f"/notes/{self.note1.slug}/"
        self.assertEqual(self.note1.get_absolute_url(), expected_url)

        # Доступ по slug
        response = self.client.get(expected_url)
        self.assertEqual(response.status_code, 200)

        # 404 при неверном slug
        response_404 = self.client.get("/notes/unknown-slug-123/")
        self.assertEqual(response_404.status_code, 404)

    def test_context_processor(self):
        """Проверка пользовательского контекстного процессора."""
        response = self.client.get("/notes/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["site_name"], "Reminder")
        self.assertEqual(response.context["global_notes_count"], 2)
        self.assertEqual(response.context["global_active_reminders_count"], 3)
