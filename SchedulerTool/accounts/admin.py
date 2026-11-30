from django.contrib import admin
from .models import CoachProfile, LoginToken


@admin.register(CoachProfile)
class CoachProfileAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'user', 'role', 'color')
    list_filter = ('role',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'user__email')


@admin.register(LoginToken)
class LoginTokenAdmin(admin.ModelAdmin):
    list_display = ('user', 'created_at', 'expires_at', 'used_at')
    list_filter = ('used_at',)
    search_fields = ('user__email', 'user__username')
    readonly_fields = ('user', 'token', 'created_at', 'expires_at', 'used_at')

    def has_add_permission(self, request):
        return False
