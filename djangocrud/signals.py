# djangocrud/signals.py
from django.contrib.auth.models import Group, Permission, User
from django.db.models.signals import post_migrate
from django.dispatch import receiver
from django.contrib.contenttypes.models import ContentType

@receiver(post_migrate)
def create_manager_group(sender, **kwargs):
    # Solo ejecutamos en nuestra app (no en todas las migraciones de Django)
    if sender.name != "djangocrud":
        return

    group, created = Group.objects.get_or_create(name="Administrador")

    user_ct = ContentType.objects.get_for_model(User)

    # Solo permisos seguros
    perms = Permission.objects.filter(
        content_type=user_ct,
        codename__in=["view_user", "change_user"]
    )
    group.permissions.set(perms)
    group.save()
