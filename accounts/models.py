from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ('employee', 'Сотрудник'),
        ('manager', 'Менеджер'),
        ('admin', 'Администратор'),
    ]
    role = models.CharField('Роль', max_length=20, choices=ROLE_CHOICES, default='employee')

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def is_manager_or_admin(self):
        return self.role in ('manager', 'admin') or self.is_superuser

    def is_admin_role(self):
        return self.role == 'admin' or self.is_superuser
