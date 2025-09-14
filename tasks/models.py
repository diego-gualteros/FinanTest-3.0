from django.db import models
from django.contrib.auth.models import User
from django.db import models

class AdminLog(models.Model):
    admin_name = models.CharField(max_length=150)
    action = models.CharField(max_length=200)
    target_user = models.CharField(max_length=150, blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.timestamp} - {self.admin_name} - {self.action}"

# Create your models here.
class Task(models.Model):
    titulo = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    f_creacion = models.DateTimeField(null=True)
    diaCompletado = models.DateTimeField(null=True, blank=True)
    importante = models.BooleanField(default=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.titulo + '- by ' + self.user.username