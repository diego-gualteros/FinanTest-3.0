from django.urls import path
from . import views

urlpatterns = [
    # 🔐 Autenticación
    path("signin/", views.signin, name="signin"),
    path("signup/", views.signup, name="signup"),
    path("verify_token/", views.verify_token, name="verify_token"),
    path("logout/", views.signout, name="logout"),

    # 🏠 Página principal
    path("", views.home, name="home"),

    # ✅ Tareas
    path("tasks/", views.tasks, name="tasks"),
    path("tasks/create/", views.create_task, name="create_task"),
    path("tasks/<int:task_id>/", views.lista, name="lista"),
    path("tasks/<int:task_id>/complete/", views.completar, name="completar"),

    # 📊 Panel de administrador
    path("admin-panel/", views.admin_panel, name="admin_panel"),
    path("admin-panel/export/", views.export_users_csv, name="export_users_csv"),
    path("admin-panel/delete/<int:user_id>/", views.delete_user, name="delete_user"),
    path("admin-panel/edit/<int:user_id>/", views.edit_user, name="edit_user"),

    # 📄 PDF
    path("generar-pdf/", views.generar_pdf, name="generar_pdf"),
]
