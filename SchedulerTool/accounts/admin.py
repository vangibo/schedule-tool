from django.contrib import admin
from .models import CoachProfile


@admin.register(CoachProfile)
class CoachProfileAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'user', 'role', 'color')
    list_filter = ('role',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name')
