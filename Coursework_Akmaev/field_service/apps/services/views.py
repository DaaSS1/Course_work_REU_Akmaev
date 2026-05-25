from django.db.models import ProtectedError
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated

from apps.users.permissions import IsManagerOrAdmin

from .models import Service
from .serializers import ServiceSerializer


class ServiceViewSet(viewsets.ModelViewSet):
    serializer_class = ServiceSerializer
    queryset = Service.objects.all()
    filter_backends = (DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter)
    filterset_fields = ("is_active",)
    search_fields = ("name", "description")
    ordering_fields = ("created_at", "base_price", "name")
    ordering = ("name",)

    def get_permissions(self):
        if self.action == "list":
            return [AllowAny()]
        if self.action == "retrieve":
            return [IsAuthenticated()]
        return [IsManagerOrAdmin()]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if not user.is_authenticated or not (user.is_manager_role or user.is_admin_role):
            return queryset.filter(is_active=True)
        return queryset

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as exc:
            protected_count = len(exc.protected_objects)
            raise ValidationError(
                {
                    "detail": (
                        "Услугу нельзя удалить, потому что по ней уже есть заявки. "
                        "Для скрытия услуги используйте PATCH и установите is_active=false."
                    ),
                    "protected_objects_count": protected_count,
                }
            ) from exc
