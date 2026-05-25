from django.conf import settings
from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.requests.models import ServiceRequest
from apps.services.models import Service

from .serializers import RegisterSerializer, UserSerializer


User = get_user_model()


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = (AllowAny,)


class MeView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class DemoContextView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        responses={
            200: {
                "type": "object",
                "description": "Демо-контекст: тестовые пользователи, JWT-токены, услуги и заявки.",
            }
        }
    )
    def get(self, request):
        if not settings.DEBUG:
            raise PermissionDenied("Демо-контекст доступен только при DEBUG=True.")

        demo_usernames = ("admin", "manager", "worker1", "worker2", "client1", "client2")
        users = User.objects.filter(username__in=demo_usernames).order_by("id")
        auth = {}
        for user in users:
            refresh = RefreshToken.for_user(user)
            auth[user.username] = {
                "user": UserSerializer(user).data,
                "password": self._demo_password(user.username),
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            }

        services = [
            {
                "id": service.id,
                "name": service.name,
                "is_active": service.is_active,
                "base_price": str(service.base_price),
            }
            for service in Service.objects.order_by("id")
        ]
        requests = [
            {
                "id": item.id,
                "title": item.title,
                "status": item.status,
                "priority": item.priority,
                "client_id": item.client_id,
                "client_username": item.client.username,
                "assigned_worker_id": item.assigned_worker_id,
                "assigned_worker_username": item.assigned_worker.username if item.assigned_worker else None,
                "service_id": item.service_id,
                "service_name": item.service.name,
            }
            for item in ServiceRequest.objects.select_related("client", "assigned_worker", "service").order_by("id")
        ]

        return Response(
            {
                "base_url": request.build_absolute_uri("/").rstrip("/"),
                "how_to_use": {
                    "admin_token": "Используйте auth.admin.access для услуг, заявок, назначения и истории.",
                    "worker1_token": "Используйте auth.worker1.access для start и complete заявок, назначенных worker1.",
                    "content_type": "Для POST/PATCH выбирайте Body -> raw -> JSON.",
                },
                "auth": auth,
                "ids": {
                    "workers": {
                        "worker1": auth.get("worker1", {}).get("user", {}).get("id"),
                        "worker2": auth.get("worker2", {}).get("user", {}).get("id"),
                    },
                    "clients": {
                        "client1": auth.get("client1", {}).get("user", {}).get("id"),
                        "client2": auth.get("client2", {}).get("user", {}).get("id"),
                    },
                },
                "services": services,
                "requests": requests,
            }
        )

    def _demo_password(self, username):
        passwords = {
            "admin": "admin12345",
            "manager": "manager12345",
            "worker1": "worker12345",
            "worker2": "worker12345",
            "client1": "client12345",
            "client2": "client12345",
        }
        return passwords.get(username)
