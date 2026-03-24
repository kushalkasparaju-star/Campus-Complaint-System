from django.contrib import admin

from .models import Issue, IssueAuditLog, SavedFilter, StatusHistory


@admin.register(Issue)
class IssueAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "status", "priority", "created_by", "assigned_to", "created_at")
    list_filter = ("category", "status", "priority")
    search_fields = ("title", "description", "block_or_room")


@admin.register(StatusHistory)
class StatusHistoryAdmin(admin.ModelAdmin):
    list_display = ("issue", "old_status", "new_status", "changed_by", "changed_at")


@admin.register(IssueAuditLog)
class IssueAuditLogAdmin(admin.ModelAdmin):
    list_display = ("issue", "field_name", "old_value", "new_value", "changed_by", "changed_at")
    list_filter = ("field_name",)


@admin.register(SavedFilter)
class SavedFilterAdmin(admin.ModelAdmin):
    list_display = ("user", "name", "created_at")
