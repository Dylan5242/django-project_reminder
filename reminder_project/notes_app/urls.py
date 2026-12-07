from django.urls import path
from . import views

urlpatterns = [
    # Главная страница (перенаправление/список заметок)
    path('', views.NoteListView.as_view(), name='home'),

    # Заметки (CBV + DataMixin)
    path('notes/', views.NoteListView.as_view(), name='notes_list'),
    path('notes/create/', views.NoteCreateView.as_view(), name='note_create'),
    path('notes/<int:note_id>/', views.NoteDetailView.as_view(), name='note_detail'),
    path('notes/<int:note_id>/edit/', views.NoteUpdateView.as_view(), name='note_update'),
    path('notes/<int:note_id>/delete/', views.note_delete, name='note_delete'),
    path('notes/<slug:slug>/', views.NoteDetailView.as_view(), name='note_detail_slug'),

    # Напоминания (CBV + DataMixin + POST-обработка)
    path('reminders/', views.ReminderListView.as_view(), name='reminders_list'),
    path('reminders/create/', views.ReminderCreateView.as_view(), name='reminder_create'),
    path(
        'reminders/<int:reminder_id>/edit/',
        views.ReminderUpdateView.as_view(),
        name='reminder_update',
    ),
    path('reminders/<int:reminder_id>/cancel/', views.reminder_cancel, name='reminder_cancel'),
    path('reminders/by-date/', views.reminders_by_date, name='by_date'),
    path('reminders/related/', views.reminders_with_notes, name='reminders_with_notes'),
    path('search/', views.reminder_search, name='reminder_search'),
    path('statistics/', views.StatisticsView.as_view(), name='statistics'),

    # Демонстрационные маршруты из методички (с конвертерами <int:room_id> и <int:booking_id>)
    path('rooms/<int:room_id>/', views.room_detail, name='room_detail'),
    path('bookings/<int:booking_id>/', views.booking_detail, name='booking_detail'),
]
