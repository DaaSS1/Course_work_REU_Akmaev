from django.contrib import admin

from apps.users.models import User

from .models import RequestStatusHistory, ServiceRequest


class RequestStatusHistoryInline(admin.TabularInline):
    model = RequestStatusHistory
    extra = 0
    readonly_fields = ("old_status", "new_status", "changed_by", "comment", "changed_at")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "client", "service", "assigned_worker", "status", "priority", "created_at")
    list_filter = ("status", "priority", "service", "created_at", "completed_at")
    search_fields = ("title", "description", "address", "contact_phone", "client__username", "assigned_worker__username")
    readonly_fields = ("created_at", "updated_at", "completed_at")
    autocomplete_fields = ("client", "service", "assigned_worker")
    inlines = (RequestStatusHistoryInline,)
    ordering = ("-created_at",)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "assigned_worker":
            kwargs["queryset"] = User.objects.filter(role=User.Roles.FIELD_WORKER)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        old_status = None
        if change:
            old_status = ServiceRequest.objects.filter(pk=obj.pk).values_list("status", flat=True).first()
        super().save_model(request, obj, form, change)
        if old_status and old_status != obj.status:
            RequestStatusHistory.objects.create(
                service_request=obj,
                old_status=old_status,
                new_status=obj.status,
                changed_by=request.user,
                comment="Изменено через Django Admin",
            )


@admin.register(RequestStatusHistory)
class RequestStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ("service_request", "old_status", "new_status", "changed_by", "changed_at")
    list_filter = ("old_status", "new_status", "changed_at")
    search_fields = ("service_request__title", "changed_by__username", "comment")
    readonly_fields = ("service_request", "old_status", "new_status", "changed_by", "comment", "changed_at")
    ordering = ("-changed_at",)

    def has_add_permission(self, request):
        return False
