from rest_framework.permissions import BasePermission, SAFE_METHODS


class ServiceRequestPermission(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.is_admin_role:
            return True
        if request.method in SAFE_METHODS:
            return True
        if obj.status == obj.Status.COMPLETED:
            return False
        if view.action == "assign":
            return user.is_manager_role
        if view.action == "cancel":
            return user.is_manager_role or obj.client_id == user.id
        if view.action in ("start", "complete"):
            return user.is_field_worker_role and obj.assigned_worker_id == user.id
        if user.is_manager_role:
            return True
        if user.is_client_role:
            return obj.client_id == user.id and obj.status == obj.Status.NEW
        if user.is_field_worker_role:
            return obj.assigned_worker_id == user.id and request.method in ("PATCH",)
        return False
