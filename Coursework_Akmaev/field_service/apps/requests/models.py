from django.conf import settings
from django.db import models
from django.utils import timezone


class ServiceRequest(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новая"
        ASSIGNED = "assigned", "Назначена"
        IN_PROGRESS = "in_progress", "В работе"
        COMPLETED = "completed", "Завершена"
        CANCELLED = "cancelled", "Отменена"

    class Priority(models.TextChoices):
        LOW = "low", "Низкий"
        MEDIUM = "medium", "Средний"
        HIGH = "high", "Высокий"
        URGENT = "urgent", "Срочный"

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="клиент",
        related_name="client_requests",
        on_delete=models.CASCADE,
    )
    service = models.ForeignKey(
        "services.Service",
        verbose_name="услуга",
        related_name="requests",
        on_delete=models.PROTECT,
    )
    assigned_worker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="исполнитель",
        related_name="assigned_requests",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    title = models.CharField("заголовок", max_length=200)
    description = models.TextField("описание")
    address = models.CharField("адрес", max_length=255)
    contact_phone = models.CharField("контактный телефон", max_length=30)
    preferred_datetime = models.DateTimeField("желательные дата и время")
    status = models.CharField("статус", max_length=20, choices=Status.choices, default=Status.NEW)
    priority = models.CharField("приоритет", max_length=20, choices=Priority.choices, default=Priority.MEDIUM)
    manager_comment = models.TextField("комментарий менеджера", blank=True)
    worker_comment = models.TextField("комментарий исполнителя", blank=True)
    created_at = models.DateTimeField("создана", auto_now_add=True)
    updated_at = models.DateTimeField("обновлена", auto_now=True)
    completed_at = models.DateTimeField("завершена", null=True, blank=True)

    class Meta:
        verbose_name = "заявка"
        verbose_name_plural = "заявки"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("status", "priority")),
            models.Index(fields=("created_at",)),
        ]

    def __str__(self):
        return f"#{self.pk} {self.title}"

    def set_completed_timestamp(self):
        self.completed_at = timezone.now()


class RequestStatusHistory(models.Model):
    service_request = models.ForeignKey(
        ServiceRequest,
        verbose_name="заявка",
        related_name="history",
        on_delete=models.CASCADE,
    )
    old_status = models.CharField("старый статус", max_length=20, choices=ServiceRequest.Status.choices, blank=True)
    new_status = models.CharField("новый статус", max_length=20, choices=ServiceRequest.Status.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="изменил",
        related_name="request_status_changes",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    comment = models.TextField("комментарий", blank=True)
    changed_at = models.DateTimeField("изменено", auto_now_add=True)

    class Meta:
        verbose_name = "история статуса заявки"
        verbose_name_plural = "история статусов заявок"
        ordering = ("-changed_at",)

    def __str__(self):
        return f"{self.service_request_id}: {self.old_status or '-'} -> {self.new_status}"
