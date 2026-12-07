"""
Модульные и интеграционные тесты для Django ORM моделей и представлений Reminder.
Проверяют базовые запросы, фильтрацию, поиск, сортировку, связи, агрегаты и пагинацию.
"""

from datetime import date, time, timedelta
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.test import Client, TestCase
from django.urls import reverse

from .forms import NoteForm, ReminderFilterForm, ReminderForm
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

    # =================================================================
    # 10. Проверка форм ПР11 (forms.Form и ModelForm)
    # =================================================================

    def test_reminder_filter_form_valid_and_invalid(self):
        """Проверка формы фильтрации ReminderFilterForm: валидные и невалидные данные."""
        # Валидная форма
        valid_form = ReminderFilterForm(
            data={
                "date": "2026-11-20",
                "category": self.cat_study.id,
                "status": "active",
                "priority": "high",
                "sort": "priority",
            }
        )
        self.assertTrue(valid_form.is_valid())
        self.assertEqual(valid_form.cleaned_data["date"], date(2026, 11, 20))
        self.assertEqual(valid_form.cleaned_data["category"], self.cat_study)

        # Невалидная форма (некорректная дата)
        invalid_form = ReminderFilterForm(
            data={"date": "invalid-date-format", "status": "unknown_status"}
        )
        self.assertFalse(invalid_form.is_valid())
        self.assertIn("date", invalid_form.errors)
        self.assertIn("status", invalid_form.errors)

        # Запрос с некорректными GET-параметрами не вызывает исключений сервера (500)
        response = self.client.get("/reminders/?date=invalid-date&status=unknown")
        self.assertEqual(response.status_code, 200)
        self.assertIn("filter_form", response.context)

    def test_note_form_validation(self):
        """Проверка валидации полей ModelForm NoteForm."""
        # Слишком короткий заголовок (< 3 символов)
        form_short = NoteForm(
            data={
                "title": "AB",
                "content": "Test content",
            }
        )
        self.assertFalse(form_short.is_valid())
        self.assertIn("title", form_short.errors)

        # Корректная форма
        form_valid = NoteForm(
            data={
                "title": "Новая валидная заметка",
                "content": "Тестовое содержание",
                "tags": "тест, django",
            }
        )
        self.assertTrue(form_valid.is_valid())
        note = form_valid.save()
        self.assertIsNotNone(note.id)
        self.assertEqual(note.title, "Новая валидная заметка")

    def test_reminder_form_due_date_and_conflict_validation(self):
        """Проверка валидации срока и проверки конфликтов в ReminderForm."""
        tomorrow = date.today() + timedelta(days=1)
        yesterday = date.today() - timedelta(days=1)

        # Срок в прошлом для нового напоминания отклоняется
        past_form = ReminderForm(
            data={
                "title": "Задача в прошлом",
                "due_date": yesterday,
                "priority": "medium",
            }
        )
        self.assertFalse(past_form.is_valid())
        self.assertIn("due_date", past_form.errors)

        # Создаем первое напоминание на завтра
        initial_form = ReminderForm(
            data={
                "title": "Синхронизация команды",
                "due_date": tomorrow,
                "due_time": "15:00:00",
                "priority": "high",
            }
        )
        self.assertTrue(initial_form.is_valid())
        r1 = initial_form.save()

        # Попытка создать конфликтное активное напоминание на то же время отклоняется
        conflict_form = ReminderForm(
            data={
                "title": "Синхронизация команды",
                "due_date": tomorrow,
                "due_time": "15:00:00",
                "priority": "medium",
            }
        )
        self.assertFalse(conflict_form.is_valid())
        self.assertIn("__all__", conflict_form.errors)

        # При редактировании существующего объекта конфликт сам с собой исключается
        edit_form = ReminderForm(
            data={
                "title": "Синхронизация команды",
                "due_date": tomorrow,
                "due_time": "15:00:00",
                "priority": "critical",
            },
            instance=r1,
        )
        self.assertTrue(edit_form.is_valid(), edit_form.errors)

    def test_cancelled_reminder_does_not_conflict(self):
        """Отмененное напоминание освобождает время и не создает конфликт (п. 14 чек-листа)."""
        future_date = date.today() + timedelta(days=5)
        # Отменяем r1
        r = Reminder.objects.create(
            title="Отмененная встреча",
            due_date=future_date,
            due_time=time(10, 0),
            priority=Reminder.Priority.LOW,
            status=Reminder.Status.CANCELLED,
        )
        self.assertEqual(r.status, Reminder.Status.CANCELLED)

        # Создаем новое напоминание на то же время — должно пройти без ошибок
        new_form = ReminderForm(
            data={
                "title": "Отмененная встреча",
                "due_date": future_date,
                "due_time": "10:00:00",
                "priority": "high",
            }
        )
        self.assertTrue(new_form.is_valid())

    def test_note_crud_views(self):
        """Проверка представлений создания, редактирования и удаления заметки."""
        # 1. GET создание
        get_res = self.client.get(reverse("note_create"))
        self.assertEqual(get_res.status_code, 200)
        self.assertIn("form", get_res.context)

        # 2. POST создание
        post_res = self.client.post(
            reverse("note_create"),
            {
                "title": "Заметка через View",
                "content": "Создана интеграционным тестом",
                "tags": "test, forms",
            },
        )
        self.assertEqual(post_res.status_code, 302)
        created_note = Note.objects.get(title="Заметка через View")

        # 3. GET редактирование
        edit_get = self.client.get(reverse("note_update", args=[created_note.id]))
        self.assertEqual(edit_get.status_code, 200)

        # 4. POST редактирование
        edit_post = self.client.post(
            reverse("note_update", args=[created_note.id]),
            {
                "title": "Обновленная заметка",
                "content": "Новое содержание",
                "tags": "updated",
            },
        )
        self.assertEqual(edit_post.status_code, 302)
        created_note.refresh_from_db()
        self.assertEqual(created_note.title, "Обновленная заметка")

        # 5. GET удаление запрещено (требуется POST)
        del_get = self.client.get(reverse("note_delete", args=[created_note.id]))
        self.assertEqual(del_get.status_code, 405)

        # 6. POST удаление
        del_post = self.client.post(reverse("note_delete", args=[created_note.id]))
        self.assertEqual(del_post.status_code, 302)
        self.assertFalse(Note.objects.filter(id=created_note.id).exists())

    def test_reminder_cancel_view_protection_and_execution(self):
        """Проверка отмены напоминания: защита от GET и корректный POST."""
        # GET-запрос должен возвращать 405 Method Not Allowed (п. 20 чек-листа)
        get_res = self.client.get(reverse("reminder_cancel", args=[self.rem1.id]))
        self.assertEqual(get_res.status_code, 405)

        # POST-запрос успешно отменяет напоминание
        post_res = self.client.post(reverse("reminder_cancel", args=[self.rem1.id]))
        self.assertEqual(post_res.status_code, 302)
        self.rem1.refresh_from_db()
        self.assertEqual(self.rem1.status, Reminder.Status.CANCELLED)
        self.assertFalse(self.rem1.is_completed)

        # Запрос к несуществующему напоминанию возвращает 404
        res_404 = self.client.post(reverse("reminder_cancel", args=[99999]))
        self.assertEqual(res_404.status_code, 404)

    # =================================================================
    # 11. Проверка CBV и примеси DataMixin (КР-4)
    # =================================================================

    def test_cbv_datamixin_context_and_titles(self):
        """Проверка заголовков, button_text и total_count, формируемых DataMixin."""
        notes_res = self.client.get(reverse("notes_list"))
        self.assertEqual(notes_res.status_code, 200)
        self.assertEqual(notes_res.context["title"], "Заметки")
        self.assertEqual(notes_res.context["total_count"], 2)

        detail_res = self.client.get(reverse("note_detail", args=[self.note1.id]))
        self.assertEqual(detail_res.status_code, 200)
        self.assertEqual(detail_res.context["title"], self.note1.title)
        self.assertEqual(detail_res.context["related_reminders"].count(), 2)

        create_res = self.client.get(reverse("note_create"))
        self.assertEqual(create_res.status_code, 200)
        self.assertEqual(create_res.context["title"], "Создание новой заметки")
        self.assertEqual(create_res.context["button_text"], "Создать заметку")

        reminders_res = self.client.get(reverse("reminders_list"))
        self.assertEqual(reminders_res.status_code, 200)
        self.assertEqual(reminders_res.context["title"], "Напоминания")
        self.assertEqual(reminders_res.context["total_count"], 4)

        stats_res = self.client.get(reverse("statistics"))
        self.assertEqual(stats_res.status_code, 200)
        self.assertEqual(stats_res.context["title"], "Статистика")

    def test_notes_pagination_preserves_filters(self):
        """Проверка постраничного вывода заметок с сохранением параметров фильтрации."""
        for i in range(6):
            Note.objects.create(
                user=self.user,
                category=self.cat_work,
                title=f"Пагинация заметка {i + 1}",
                content="Контент для проверки постраничного вывода.",
                tags="page",
            )

        res = self.client.get(
            reverse("notes_list"),
            {"category": self.cat_work.id, "q": "Пагинация", "sort": "title", "page": 2},
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.context["is_paginated"])
        self.assertEqual(res.context["total_count"], 6)
        self.assertEqual(res.context["page_obj"].number, 2)
        self.assertEqual(len(res.context["notes"]), 2)
        query_params = res.context["query_params"]
        self.assertIn(f"category={self.cat_work.id}", query_params)
        self.assertIn("sort=title", query_params)
        self.assertNotIn("page=", query_params)

    def test_server_side_owner_assignment_on_create(self):
        """Проверка назначения владельца на стороне сервера по авторизованному пользователю."""
        other_user = User.objects.create_user(
            username="author2",
            email="author2@example.com",
            password="password123",
        )
        self.client.force_login(other_user)

        note_res = self.client.post(
            reverse("note_create"),
            {
                "title": "Заметка авторизованного автора",
                "content": "Текст заметки",
                "tags": "auth",
            },
        )
        self.assertEqual(note_res.status_code, 302)
        created_note = Note.objects.get(title="Заметка авторизованного автора")
        self.assertEqual(created_note.user, other_user)

        tomorrow = date.today() + timedelta(days=2)
        rem_res = self.client.post(
            reverse("reminder_create"),
            {
                "title": "Напоминание авторизованного автора",
                "due_date": tomorrow.isoformat(),
                "priority": Reminder.Priority.HIGH,
            },
        )
        self.assertEqual(rem_res.status_code, 302)
        created_rem = Reminder.objects.get(title="Напоминание авторизованного автора")
        self.assertEqual(created_rem.user, other_user)

    def test_reminder_update_cbv(self):
        """Проверка редактирования напоминания через UpdateView."""
        tomorrow = date.today() + timedelta(days=3)
        res_get = self.client.get(reverse("reminder_update", args=[self.rem1.id]))
        self.assertEqual(res_get.status_code, 200)
        self.assertIn("Редактирование напоминания:", res_get.context["title"])

        res_post = self.client.post(
            reverse("reminder_update", args=[self.rem1.id]),
            {
                "title": "Обновлённое напоминание CBV",
                "due_date": tomorrow.isoformat(),
                "priority": Reminder.Priority.CRITICAL,
            },
        )
        self.assertEqual(res_post.status_code, 302)
        self.rem1.refresh_from_db()
        self.assertEqual(self.rem1.title, "Обновлённое напоминание CBV")
        self.assertEqual(self.rem1.priority, Reminder.Priority.CRITICAL)
