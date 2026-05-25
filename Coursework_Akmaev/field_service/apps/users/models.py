from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Roles(models.TextChoices):
        ADMIN = "admin", "Администратор"
        MANAGER = "manager", "Менеджер"
        FIELD_WORKER = "field_worker", "Выездной сотрудник"
        CLIENT = "client", "Клиент"

    role = models.CharField(
        "роль",
        max_length=20,
        choices=Roles.choices,
        default=Roles.CLIENT,
    )

    class Meta:
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    def __str__(self):
        full_name = self.get_full_name()
        return f"{self.username} ({full_name})" if full_name else self.username

    @property
    def is_admin_role(self):
        return self.is_superuser or self.role == self.Roles.ADMIN

    @property
    def is_manager_role(self):
        return self.role == self.Roles.MANAGER

    @property
    def is_field_worker_role(self):
        return self.role == self.Roles.FIELD_WORKER

    @property
    def is_client_role(self):
        return self.role == self.Roles.CLIENT
