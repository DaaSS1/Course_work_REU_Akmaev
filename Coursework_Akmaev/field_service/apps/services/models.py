from django.db import models


class Service(models.Model):
    name = models.CharField("название", max_length=150, unique=True)
    description = models.TextField("описание", blank=True)
    base_price = models.DecimalField("базовая цена", max_digits=10, decimal_places=2)
    estimated_duration_minutes = models.PositiveIntegerField("плановая длительность, минут")
    is_active = models.BooleanField("активна", default=True)
    created_at = models.DateTimeField("создана", auto_now_add=True)
    updated_at = models.DateTimeField("обновлена", auto_now=True)

    class Meta:
        verbose_name = "услуга"
        verbose_name_plural = "услуги"
        ordering = ("name",)

    def __str__(self):
        return self.name
