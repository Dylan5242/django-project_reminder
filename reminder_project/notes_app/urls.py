from django.urls import path
from . import views

urlpatterns = [
    # Главная страница (перенаправление/список заметок)
    path('', views.notes_list, name='home'),

    # Заметки
    path('notes/', views.notes_list, name='notes_list'),
    path('notes/create/', views.note_create, name='note_create'),
    path('notes/<int:note_id>/', views.note_detail, name='note_detail'),
    path('notes/<int:note_id>/edit/', views.note_update, name='note_update'),
    path('notes/<int:note_id>/delete/', views.note_delete, name='note_delete'),
    path('notes/<slug:slug>/', views.note_detail, name='note_detail_slug'),

    # Напоминания
    path('reminders/', views.reminders_list, name='reminders_list'),
    path('reminders/create/', views.reminder_create, name='reminder_create'),
    path('reminders/<int:reminder_id>/edit/', views.reminder_update, name='reminder_update'),
    path('reminders/<int:reminder_id>/cancel/', views.reminder_cancel, name='reminder_cancel'),
    path('reminders/by-date/', views.reminders_by_date, name='by_date'),
    path('reminders/related/', views.reminders_with_notes, name='reminders_with_notes'),
    path('search/', views.reminder_search, name='reminder_search'),
    path('statistics/', views.statistics, name='statistics'),

    # Демонстрационные маршруты из методички (с конвертерами <int:room_id> и <int:booking_id>)
    path('rooms/<int:room_id>/', views.room_detail, name='room_detail'),
    path('bookings/<int:booking_id>/', views.booking_detail, name='booking_detail'),
]
