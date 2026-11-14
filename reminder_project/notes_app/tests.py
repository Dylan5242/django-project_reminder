from django.test import TestCase, Client


class RoutingAndNotFoundTestCase(TestCase):
    def setUp(self):
        self.client = Client()

    def test_notes_list_status_200(self):
        """Проверка списка заметок: возвращает 200 OK."""
        response = self.client.get("/notes/")
        self.assertEqual(response.status_code, 200)

    def test_existing_note_status_200(self):
        """Проверка существующей заметки (#1): возвращает 200 OK."""
        response = self.client.get("/notes/1/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Архитектура Roomly")

    def test_nonexistent_note_id_status_404(self):
        """
        Проверка существующего маршрута с несуществующим числовым идентификатором.
        Этап: выполнение View (поиск объекта в репозитории/БД -> Http404).
        """
        response = self.client.get("/notes/99999/")
        self.assertEqual(response.status_code, 404)

    def test_text_instead_of_int_status_404(self):
        """
        Проверка маршрута с текстом вместо числа: /notes/abc/.
        Этап: URL Resolution (конвертер <int:note_id> не пропускает 'abc').
        """
        response = self.client.get("/notes/abc/")
        self.assertEqual(response.status_code, 404)

    def test_nonexistent_route_status_404(self):
        """
        Проверка полностью несуществующего маршрута: /unknown-page/.
        Этап: URL Resolution (маршрут не найден в urlpatterns).
        """
        response = self.client.get("/unknown-page/")
        self.assertEqual(response.status_code, 404)

    def test_room_converter_int_success(self):
        """Проверка демонстрационного маршрута /rooms/<int:room_id>/ со существующей комнатой."""
        response = self.client.get("/rooms/101/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Стандартный одноместный")

    def test_room_converter_int_nonexistent_id(self):
        """Проверка демонстрационного маршрута /rooms/9999/ (комната не найдена -> 404)."""
        response = self.client.get("/rooms/9999/")
        self.assertEqual(response.status_code, 404)

    def test_room_converter_int_text_rejected(self):
        """Проверка демонстрационного маршрута /rooms/deluxe/ (текст вместо int -> 404 на уровне URL)."""
        response = self.client.get("/rooms/deluxe/")
        self.assertEqual(response.status_code, 404)

    def test_reminders_list(self):
        """Проверка страницы всех напоминаний."""
        response = self.client.get("/reminders/")
        self.assertEqual(response.status_code, 200)

    def test_reminders_by_date(self):
        """Проверка страницы фильтрации по дате."""
        response = self.client.get("/reminders/by-date/?date=2026-10-18")
        self.assertEqual(response.status_code, 200)
