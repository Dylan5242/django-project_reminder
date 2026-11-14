from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('notes_app.urls')),
]

# Кастомный обработчик 404 ошибки (срабатывает при DEBUG = False)
handler404 = 'notes_app.views.custom_page_not_found'
