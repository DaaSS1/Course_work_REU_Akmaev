from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.services.models import Service
from apps.users.serializers import UserSerializer

from .models import RequestStatusHistory, ServiceRequest


User = get_user_model()


class ServiceRequestSerializer(serializers.ModelSerializer):
    client = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), required=False)
    assigned_worker = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Roles.FIELD_WORKER),
        required=False,
        allow_null=True,
    )
    service = serializers.PrimaryKeyRelatedField(queryset=Service.objects.filter(is_active=True))
    client_detail = UserSerializer(source="client", read_only=True)
    assigned_worker_detail = UserSerializer(source="assigned_worker", read_only=True)
    service_name = serializers.CharField(source="service.name", read_only=True)

    class Meta:
        model = ServiceRequest
        fields = (
            "id",
            "client",
            "client_detail",
            "service",
            "service_name",
            "assigned_worker",
            "assigned_worker_detail",
            "title",
            "description",
            "address",
            "contact_phone",
            "preferred_datetime",
            "status",
            "priority",
            "manager_comment",
            "worker_comment",
            "created_at",
            "updated_at",
            "completed_at",
        )
        read_only_fields = ("id", "created_at", "updated_at", "completed_at")

    def validate_assigned_worker(self, value):
        if value and value.role != User.Roles.FIELD_WORKER:
            raise serializers.ValidationError("Исполнителем может быть только пользователь с ролью field_worker.")
        return value

    def validate(self, attrs):
        request = self.context["request"]
        user = request.user
        instance = self.instance
        status = attrs.get("status", instance.status if instance else ServiceRequest.Status.NEW)
        assigned_worker = attrs.get("assigned_worker", instance.assigned_worker if instance else None)

        if user.is_client_role:
            if "client" in attrs and attrs["client"] != user:
                raise serializers.ValidationError({"client": "Клиент может создавать заявки только от своего имени."})
            forbidden_fields = {"assigned_worker", "status", "manager_comment"}
            if forbidden_fields.intersection(attrs):
                raise serializers.ValidationError("Клиент не может назначать исполнителя или менять служебные поля заявки.")

        if user.is_field_worker_role:
            allowed_fields = {"worker_comment"}
            if set(attrs) - allowed_fields:
                raise serializers.ValidationError("Исполнитель может редактировать только свой комментарий.")

        if status == ServiceRequest.Status.IN_PROGRESS and not assigned_worker:
            raise serializers.ValidationError("Заявку нельзя перевести в in_progress, если исполнитель не назначен.")
        if instance and status == ServiceRequest.Status.COMPLETED and instance.status != ServiceRequest.Status.IN_PROGRESS:
            raise serializers.ValidationError("Заявку нельзя завершить, если она не находится в статусе in_progress.")
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        if request.user.is_client_role:
            validated_data["client"] = request.user
            validated_data["status"] = ServiceRequest.Status.NEW
            validated_data.pop("assigned_worker", None)
        elif "client" not in validated_data:
            raise serializers.ValidationError({"client": "Укажите клиента для заявки."})
        instance = super().create(validated_data)
        RequestStatusHistory.objects.create(
            service_request=instance,
            old_status="",
            new_status=instance.status,
            changed_by=request.user,
            comment="Заявка создана",
        )
        return instance


class AssignRequestSerializer(serializers.Serializer):
    assigned_worker = serializers.PrimaryKeyRelatedField(queryset=User.objects.filter(role=User.Roles.FIELD_WORKER))
    manager_comment = serializers.CharField(required=False, allow_blank=True)


class CommentSerializer(serializers.Serializer):
    comment = serializers.CharField(required=False, allow_blank=True)


class RequestStatusHistorySerializer(serializers.ModelSerializer):
    changed_by = UserSerializer(read_only=True)

    class Meta:
        model = RequestStatusHistory
        fields = ("id", "old_status", "new_status", "changed_by", "comment", "changed_at")
