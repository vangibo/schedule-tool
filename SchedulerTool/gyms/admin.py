from django.contrib import admin

from .models import (
    ClassCategory,
    CoachAvailability,
    Gym,
    GymBranding,
    GymConfiguration,
    GymInvitation,
    GymLocation,
    GymMembership,
    GymSubscription,
)


@admin.register(Gym)
class GymAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'status', 'contact_email', 'city', 'created_at')
    list_filter = ('status', 'country')
    search_fields = ('name', 'slug', 'contact_email', 'city')


@admin.register(GymMembership)
class GymMembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'gym', 'role', 'status', 'is_primary_admin', 'coach_color')
    list_filter = ('gym', 'role', 'status', 'is_primary_admin')
    search_fields = ('user__username', 'user__email', 'user__first_name', 'gym__name')


@admin.register(GymBranding)
class GymBrandingAdmin(admin.ModelAdmin):
    list_display = ('gym', 'app_title', 'primary_color', 'accent_color')


@admin.register(GymConfiguration)
class GymConfigurationAdmin(admin.ModelAdmin):
    list_display = ('gym', 'timezone', 'default_coaches_per_class', 'enable_shift_releases', 'enable_shift_claims')


@admin.register(GymLocation)
class GymLocationAdmin(admin.ModelAdmin):
    list_display = ('name', 'gym', 'is_primary', 'is_active')
    list_filter = ('gym', 'is_active')


@admin.register(ClassCategory)
class ClassCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'gym', 'color', 'is_active')
    list_filter = ('gym', 'is_active')


@admin.register(GymSubscription)
class GymSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('gym', 'plan', 'status', 'monthly_price_cents', 'started_at')
    list_filter = ('plan', 'status')


@admin.register(GymInvitation)
class GymInvitationAdmin(admin.ModelAdmin):
    list_display = ('email', 'gym', 'role', 'created_at', 'expires_at', 'accepted_at')
    list_filter = ('gym', 'role')
    search_fields = ('email', 'first_name', 'last_name')


@admin.register(CoachAvailability)
class CoachAvailabilityAdmin(admin.ModelAdmin):
    list_display = ('user', 'gym', 'day_of_week', 'is_available')
    list_filter = ('gym', 'day_of_week', 'is_available')
