from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.requests.models import RequestStatusHistory, ServiceRequest
from apps.services.models import Service


class Command(BaseCommand):
    help = "Создает тестовых пользователей, услуги и несколько демо-заявок."

    def handle(self, *args, **options):
        User = get_user_model()

        users = [
            ("admin", "admin12345", User.Roles.ADMIN, True, True, "Админ", "Системы"),
            ("manager", "manager12345", User.Roles.MANAGER, True, False, "Мария", "Менеджер"),
            ("worker1", "worker12345", User.Roles.FIELD_WORKER, False, False, "Иван", "Полевой"),
            ("worker2", "worker12345", User.Roles.FIELD_WORKER, False, False, "Олег", "Сервисный"),
            ("client1", "client12345", User.Roles.CLIENT, False, False, "Анна", "Клиентова"),
            ("client2", "client12345", User.Roles.CLIENT, False, False, "Петр", "Заказчиков"),
        ]

        created_users = {}
        for username, password, role, is_staff, is_superuser, first_name, last_name in users:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}@example.com",
                    "role": role,
                    "is_staff": is_staff,
                    "is_superuser": is_superuser,
                    "first_name": first_name,
                    "last_name": last_name,
                },
            )
            if created:
                user.set_password(password)
                user.save()
            created_users[username] = user

        services = [
            ("Настройка роутера", "Настройка Wi-Fi, смена пароля, проверка скорости.", Decimal("1500.00"), 60),
            ("Диагностика неисправности", "Выездная диагностика оборудования и рекомендации по ремонту.", Decimal("1200.00"), 45),
            ("Подключение оборудования", "Подключение и первичная настройка пользовательского оборудования.", Decimal("2000.00"), 90),
            ("Ремонт устройства", "Базовый ремонт устройства на месте у клиента.", Decimal("3500.00"), 120),
        ]
        service_objects = {}
        for name, description, price, duration in services:
            service, _ = Service.objects.update_or_create(
                name=name,
                defaults={
                    "description": description,
                    "base_price": price,
                    "estimated_duration_minutes": duration,
                    "is_active": True,
                },
            )
            service_objects[name] = service

        if not ServiceRequest.objects.exists():
            demo_request = ServiceRequest.objects.create(
                client=created_users["client1"],
                service=service_objects["Настройка роутера"],
                title="Настроить роутер в офисе",
                description="Нужно настроить новую сеть Wi-Fi и проверить покрытие.",
                address="Москва, ул. Тверская, 1",
                contact_phone="+7 900 000-00-01",
                preferred_datetime=timezone.now() + timezone.timedelta(days=1),
                priority=ServiceRequest.Priority.MEDIUM,
            )
            RequestStatusHistory.objects.create(
                service_request=demo_request,
                old_status="",
                new_status=ServiceRequest.Status.NEW,
                changed_by=created_users["client1"],
                comment="Демо-заявка создана seed-командой",
            )

        self.stdout.write(self.style.SUCCESS("Демо-данные готовы."))
