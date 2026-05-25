from django.db import transaction
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from .models import RequestStatusHistory, ServiceRequest
from .permissions import ServiceRequestPermission
from .serializers import (
    AssignRequestSerializer,
    CommentSerializer,
    RequestStatusHistorySerializer,
    ServiceRequestSerializer,
)


class ServiceRequestViewSet(viewsets.ModelViewSet):
    serializer_class = ServiceRequestSerializer
    queryset = ServiceRequest.objects.none()
    permission_classes = (ServiceRequestPermission,)
    filter_backends = (DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter)
    filterset_fields = ("status", "priority", "service", "client", "assigned_worker")
    search_fields = ("title", "description", "address", "contact_phone")
    ordering_fields = ("created_at", "priority", "status")
    ordering = ("-created_at",)

    def get_queryset(self):
        queryset = (
            ServiceRequest.objects.select_related("client", "service", "assigned_worker")
            .all()
        )
        user = self.request.user
        if getattr(self, "swagger_fake_view", False) or not user.is_authenticated:
            return queryset.none()
        if user.is_admin_role or user.is_manager_role:
            return queryset
        if user.is_client_role:
            return queryset.filter(client=user)
        if user.is_field_worker_role:
            return queryset.filter(assigned_worker=user)
        return queryset.none()

    def perform_update(self, serializer):
        instance = self.get_object()
        old_status = instance.status
        updated = serializer.save()
        if old_status == ServiceRequest.Status.NEW and updated.assigned_worker_id and updated.status == ServiceRequest.Status.NEW:
            updated.status = ServiceRequest.Status.ASSIGNED
            updated.save(update_fields=("status", "updated_at"))
        if updated.status == ServiceRequest.Status.COMPLETED and not updated.completed_at:
            updated.completed_at = timezone.now()
            updated.save(update_fields=("completed_at", "updated_at"))
        if old_status != updated.status:
            RequestStatusHistory.objects.create(
                service_request=updated,
                old_status=old_status,
                new_status=updated.status,
                changed_by=self.request.user,
                comment="Статус изменен через PATCH",
            )

    def perform_destroy(self, instance):
        user = self.request.user
        if not (user.is_admin_role or user.is_manager_role):
            raise PermissionDenied("Удалять заявки могут только менеджер или администратор.")
        if instance.status == ServiceRequest.Status.COMPLETED and not user.is_admin_role:
            raise PermissionDenied("Завершенную заявку может удалить только администратор.")
        instance.delete()

    def _change_status(self, service_request, new_status, comment):
        old_status = service_request.status
        service_request.status = new_status
        if new_status == ServiceRequest.Status.COMPLETED:
            service_request.completed_at = timezone.now()
        service_request.save(update_fields=("status", "completed_at", "updated_at"))
        if old_status != new_status:
            RequestStatusHistory.objects.create(
                service_request=service_request,
                old_status=old_status,
                new_status=new_status,
                changed_by=self.request.user,
                comment=comment,
            )

    @extend_schema(request=AssignRequestSerializer, responses=ServiceRequestSerializer)
    @action(detail=True, methods=("post",))
    def assign(self, request, pk=None):
        service_request = self.get_object()
        if not (request.user.is_manager_role or request.user.is_admin_role):
            raise PermissionDenied("Назначать исполнителя могут только менеджер или администратор.")
        if service_request.status == ServiceRequest.Status.COMPLETED and not request.user.is_admin_role:
            raise ValidationError("После completed заявку нельзя редактировать, кроме администратора.")
        serializer = AssignRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            service_request.assigned_worker = serializer.validated_data["assigned_worker"]
            service_request.manager_comment = serializer.validated_data.get("manager_comment", service_request.manager_comment)
            service_request.save(update_fields=("assigned_worker", "manager_comment", "updated_at"))
            self._change_status(
                service_request,
                ServiceRequest.Status.ASSIGNED,
                serializer.validated_data.get("manager_comment", "Исполнитель назначен"),
            )
        return Response(self.get_serializer(service_request).data)

    @extend_schema(request=CommentSerializer, responses=ServiceRequestSerializer)
    @action(detail=True, methods=("post",))
    def start(self, request, pk=None):
        service_request = self.get_object()
        if service_request.assigned_worker_id != request.user.id:
            raise PermissionDenied("Исполнитель может взять в работу только назначенную ему заявку.")
        if not service_request.assigned_worker_id:
            raise ValidationError("Заявку нельзя перевести в in_progress, если исполнитель не назначен.")
        if service_request.status != ServiceRequest.Status.ASSIGNED:
            raise ValidationError("В работу можно взять только заявку в статусе assigned.")
        serializer = CommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = serializer.validated_data.get("comment", "Исполнитель взял заявку в работу")
        service_request.worker_comment = comment or service_request.worker_comment
        service_request.save(update_fields=("worker_comment", "updated_at"))
        self._change_status(service_request, ServiceRequest.Status.IN_PROGRESS, comment)
        return Response(self.get_serializer(service_request).data)

    @extend_schema(request=CommentSerializer, responses=ServiceRequestSerializer)
    @action(detail=True, methods=("post",))
    def complete(self, request, pk=None):
        service_request = self.get_object()
        if service_request.assigned_worker_id != request.user.id:
            raise PermissionDenied("Завершить заявку может только назначенный исполнитель.")
        if service_request.status != ServiceRequest.Status.IN_PROGRESS:
            raise ValidationError("Заявку нельзя завершить, если она не находится в статусе in_progress.")
        serializer = CommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = serializer.validated_data.get("comment", "Работы выполнены")
        service_request.worker_comment = comment or service_request.worker_comment
        service_request.save(update_fields=("worker_comment", "updated_at"))
        self._change_status(service_request, ServiceRequest.Status.COMPLETED, comment)
        return Response(self.get_serializer(service_request).data)

    @extend_schema(request=CommentSerializer, responses=ServiceRequestSerializer)
    @action(detail=True, methods=("post",))
    def cancel(self, request, pk=None):
        service_request = self.get_object()
        if not (request.user.is_manager_role or request.user.is_admin_role or service_request.client_id == request.user.id):
            raise PermissionDenied("Отменить заявку может клиент, менеджер или администратор.")
        if service_request.status == ServiceRequest.Status.COMPLETED:
            raise ValidationError("Завершенную заявку нельзя отменить.")
        serializer = CommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self._change_status(
            service_request,
            ServiceRequest.Status.CANCELLED,
            serializer.validated_data.get("comment", "Заявка отменена"),
        )
        return Response(self.get_serializer(service_request).data)

    @action(detail=True, methods=("get",))
    def history(self, request, pk=None):
        service_request = self.get_object()
        serializer = RequestStatusHistorySerializer(service_request.history.select_related("changed_by"), many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
