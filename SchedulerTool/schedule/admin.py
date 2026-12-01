from django.contrib import admin
from django.utils.html import format_html

from .models import ClassTemplate, GymClass, ScheduleAuditLog
from .services import sync_rolling_window


@admin.register(ClassTemplate)
class ClassTemplateAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'gym', 'day_of_week', 'time_label', 'class_name', 'default_coach_1', 'default_coach_2')
    list_filter = ('gym', 'day_of_week', 'default_coach_1', 'default_coach_2')
    list_editable = ('default_coach_1', 'default_coach_2')
    ordering = ('gym', 'row_order', 'day_of_week')


class CoverageStatusFilter(admin.SimpleListFilter):
    title = 'coverage status'
    parameter_name = 'coverage'

    def lookups(self, request, model_admin):
        return [
            ('green', 'Fully Staffed (Green)'),
            ('yellow', '1 Position Open (Yellow)'),
            ('red', '2 Positions Open (Red)'),
            ('needs', 'Needs Coverage (Yellow & Red)'),
        ]

    def queryset(self, request, queryset):
        val = self.value()
        if val == 'green':
            return queryset.filter(coach_1__isnull=False, coach_2__isnull=False)
        if val == 'yellow':
            return queryset.filter(coach_1__isnull=True, coach_2__isnull=False) | queryset.filter(
                coach_1__isnull=False, coach_2__isnull=True
            )
        if val == 'red':
            return queryset.filter(coach_1__isnull=True, coach_2__isnull=True)
        if val == 'needs':
            return queryset.filter(coach_1__isnull=True) | queryset.filter(coach_2__isnull=True)
        return queryset


@admin.register(GymClass)
class GymClassAdmin(admin.ModelAdmin):
    list_display = ('date', 'gym', 'time_label', 'class_name', 'coach_1', 'coach_2', 'colored_status')
    list_filter = ('gym', 'week_start', CoverageStatusFilter, 'day_of_week', 'coach_1', 'coach_2')
    list_editable = ('coach_1', 'coach_2')
    search_fields = ('class_name', 'time_label', 'coach_1__first_name', 'coach_2__first_name')
    date_hierarchy = 'date'
    actions = ['sync_rolling_4_weeks']

    @admin.display(description='Status')
    def colored_status(self, obj):
        colors = {
            'green': ('#ecfdf5', '#065f46'),
            'yellow': ('#fffbeb', '#92400e'),
            'red': ('#fef2f2', '#991b1b'),
        }
        bg, fg = colors[obj.status]
        return format_html(
            '<span style="background:{};color:{};padding:2px 8px;border-radius:999px;font-weight:700;font-size:11px;">{}</span>',
            bg,
            fg,
            obj.status_label,
        )

    @admin.action(description='Sync rolling 4-week schedule from templates')
    def sync_rolling_4_weeks(self, request, queryset):
        weeks = sync_rolling_window()
        self.message_user(request, f'Synchronized {len(weeks)} rolling weeks.')


@admin.register(ScheduleAuditLog)
class ScheduleAuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'gym', 'action', 'actor', 'summary')
    list_filter = ('gym', 'action', 'actor')
    search_fields = ('summary',)
    readonly_fields = ('timestamp', 'gym', 'actor', 'action', 'summary')

    def has_add_permission(self, request):
        return False
