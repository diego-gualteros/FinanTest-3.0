from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout, authenticate
from django.db import IntegrityError
from .forms import TaskForm, RegistroUsuarioForm, EditUserForm
from .models import Task
from django.utils import timezone
from django.http import HttpResponse
from django.template.loader import get_template, render_to_string
from xhtml2pdf import pisa
import random
import socket
import csv
from django.core.mail import EmailMultiAlternatives
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.contrib.auth.models import User
from django.conf import settings
from django.contrib import messages
from functools import wraps
from django.core.paginator import Paginator

# ================================
# 🔒 Decorador de seguridad
# ================================
def admin_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if request.session.get("is_admin"):
            return view_func(request, *args, **kwargs)
        messages.error(request, "Acceso denegado. Inicia sesión como administrador.")
        return redirect("signin")
    return _wrapped

# 🔑 Usuario y contraseña especiales
ADMIN_CUSTOM_USER = "adminpanel"
ADMIN_CUSTOM_PASS = "12345"

# ================================
# 🔐 Autenticación
# ================================
def signin(request):
    if request.method == 'GET':
        return render(request, 'signin.html', {
            'form': AuthenticationForm()
        })
    else:
        username = request.POST.get("username")
        password = request.POST.get("password")

        # Caso 1: Usuario y contraseña especial
        if username == ADMIN_CUSTOM_USER and password == ADMIN_CUSTOM_PASS:
            request.session["is_admin"] = True
            return redirect("admin_panel")

        # Caso 2: Usuarios normales de Django
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)  # inicia sesión
            return redirect('tasks')
        else:
            return render(request, 'signin.html', {
                'form': form,
                'error': 'Usuario o contraseña incorrectos'
            })

class CustomLoginView(LoginView):
    template_name = 'accounts/login.html'

def logout_view(request):
    logout(request)
    return redirect('login')

def signout(request):
    logout(request)
    return redirect('home')

# ================================
# 📊 Panel de administrador
# ================================
@admin_required
def admin_panel(request):
    # Búsqueda
    q = request.GET.get('q', '').strip()
    filter_by = request.GET.get('filter', 'all')  # all | staff | superuser | active

    users = User.objects.all().order_by('username')

    if q:
        users = users.filter(username__icontains=q) | users.filter(email__icontains=q)

    if filter_by == 'staff':
        users = users.filter(is_staff=True)
    elif filter_by == 'superuser':
        users = users.filter(is_superuser=True)
    elif filter_by == 'active':
        users = users.filter(is_active=True)

    # Estadísticas
    stats = {
        "total": User.objects.count(),
        "staff": User.objects.filter(is_staff=True).count(),
        "superusers": User.objects.filter(is_superuser=True).count(),
        "activos": User.objects.filter(is_active=True).count(),
    }

    # Paginación
    paginator = Paginator(users, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, "admin_panel.html", {
        "page_obj": page_obj,
        "stats": stats,
        "q": q,
        "filter_by": filter_by
    })

@admin_required
def export_users_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="usuarios.csv"'

    writer = csv.writer(response)
    writer.writerow(['Username', 'Email', 'Staff', 'Superuser', 'Activo'])

    for u in User.objects.all().order_by('username'):
        writer.writerow([u.username, u.email, u.is_staff, u.is_superuser, u.is_active])

    return response

@admin_required
def delete_user(request, user_id):
    user_obj = get_object_or_404(User, id=user_id)

    if user_obj.username == getattr(settings, "ADMIN_CUSTOM_USER", "adminpanel"):
        messages.error(request, "No puedes eliminar al usuario maestro.")
        return redirect("admin_panel")

    if request.method == "POST":
        username = user_obj.username
        user_obj.delete()
        messages.success(request, f"Usuario {username} eliminado.")
        return redirect("admin_panel")

    return render(request, "confirm_delete.html", {"user_obj": user_obj})

@admin_required
def edit_user(request, user_id):
    user_obj = get_object_or_404(User, id=user_id)

    if user_obj.username == getattr(settings, "ADMIN_CUSTOM_USER", "adminpanel"):
        messages.error(request, "No puedes editar al usuario maestro.")
        return redirect("admin_panel")

    if request.method == "POST":
        form = EditUserForm(request.POST, instance=user_obj)
        if form.is_valid():
            form.save()
            messages.success(request, f"Usuario {user_obj.username} actualizado.")
            return redirect("admin_panel")
    else:
        form = EditUserForm(instance=user_obj)

    return render(request, "edit_user.html", {"form": form, "user_obj": user_obj})

# ================================
# ✉️ Registro y verificación
# ================================
def send_verification_email(email, username, token, request):
    ip_address = get_client_ip(request)
    subject = 'Código de verificación - FinanTest'
    from_email = 'FinanTest <no-reply@finantest.com>'
    to_email = [email]

    html_content = render_to_string('emails/verification_email.html', {
        'username': username,
        'token': token,
        'ip': ip_address
    })

    msg = EmailMultiAlternatives(subject, '', from_email, to_email)
    msg.attach_alternative(html_content, "text/html")
    msg.send()

def get_client_ip(request):
    x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded:
        ip = x_forwarded.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def signup(request):
    if request.method == 'POST':
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            email = form.cleaned_data.get('email')
            token = str(random.randint(100000, 999999))

            request.session['verification_token'] = token
            request.session['pending_user'] = {
                'username': user.username,
                'email': email,
                'password': form.cleaned_data.get('password1')
            }

            send_verification_email(email, user.username, token, request)
            return redirect('verify_token')
    else:
        form = RegistroUsuarioForm()

    return render(request, 'signup.html', {'form': form})

def verify_token(request):
    if request.method == 'POST':
        input_token = request.POST.get('token')
        session_token = request.session.get('verification_token')

        if input_token == session_token:
            user_data = request.session.get('pending_user')
            if user_data:
                user = User.objects.create_user(
                    username=user_data['username'],
                    email=user_data['email'],
                    password=user_data['password']
                )
                user.save()
                del request.session['verification_token']
                del request.session['pending_user']
                login(request, user)
                return redirect('tasks')

        return render(request, 'verify_token.html', {'error': 'Código incorrecto'})
    
    return render(request, 'verify_token.html')

# ================================
# 📄 PDF
# ================================
def generar_pdf(request):
    template_path = 'mi_pdf.html'
    context = {'usuario': request.user, 'tareas': Task.objects.filter(user=request.user)}
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="reporte.pdf"'

    template = get_template(template_path)
    html = template.render(context)
    pisa_status = pisa.CreatePDF(html, dest=response)

    if pisa_status.err:
        return HttpResponse('Error al generar el PDF')
    return response

# ================================
# 🏠 Vistas principales
# ================================
def signup_view(request):
    if request.method == 'POST':
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data['email']
            user.save()
            return redirect('signin')  
    else:
        form = RegistroUsuarioForm()
    return render(request, 'signup.html', {'form': form})

def home(request):
    return render(request, 'home.html')

def tasks(request):
    tasks = Task.objects.filter(user=request.user, diaCompletado__isnull=True)
    return render(request, 'tasks.html', {'tasks': tasks})

def create_task(request):
    if request.method == 'GET':
        return render(request, 'create_task.html', {
            'form': TaskForm
        })
    else:
        try:
            form = TaskForm(request.POST)
            new_task = form.save(commit=False)
            new_task.user = request.user
            new_task.save()
            return redirect('tasks')
        except ValueError:
            return render(request, 'create_task.html', {
                'form': TaskForm,
                'error': 'Por favor, introduzca datos válidos'
            })

def lista(request, task_id):
    if request.method == 'GET':
        task = get_object_or_404(Task, pk=task_id, user=request.user)
        form = TaskForm(instance=task)
        return render(request, 'lista.html', {'task': task, 'form': form})
    else:
        try:
            task = get_object_or_404(Task, pk=task_id, user=request.user)
            form = TaskForm(request.POST, instance=task)
            form.save()
            return redirect('tasks')
        except ValueError:
            return render(request, 'lista.html', {
                'task': task,
                'form': form,
                'error': "Error al actualizar trabajo"
            })

def completar(request, task_id):
    task = get_object_or_404(Task, pk=task_id, user=request.user)
    if request.method == 'POST':
        task.diaCompletado = timezone.now()
        task.save()
        return redirect('tasks')
