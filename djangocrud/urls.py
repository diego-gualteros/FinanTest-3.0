from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),   # Panel admin de Django
    path("", include("tasks.urls")),   # Rutas de tu app 'tasks'
]
