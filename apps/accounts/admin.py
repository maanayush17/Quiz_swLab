from django.contrib import admin
from django.contrib import messages
from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'is_setter_approved', 'created_at', 'get_email')
    list_filter = ('role', 'is_setter_approved', 'created_at')
    search_fields = ('user__username', 'user__email', 'user__first_name', 'user__last_name')
    list_editable = ('is_setter_approved',)
    actions = ['approve_setters', 'reject_setters']

    def get_email(self, obj):
        return obj.user.email
    get_email.short_description = 'Email'

    @admin.action(description="✓ Approve selected Quiz Setters (Grant Host Privileges)")
    def approve_setters(self, request, queryset):
        count = queryset.update(is_setter_approved=True)
        self.message_user(request, f"{count} quiz setter(s) have been successfully approved.", messages.SUCCESS)

    @admin.action(description="✗ Revoke approval for selected Quiz Setters")
    def reject_setters(self, request, queryset):
        count = queryset.update(is_setter_approved=False)
        self.message_user(request, f"{count} quiz setter(s) have had their approval revoked.", messages.WARNING)
