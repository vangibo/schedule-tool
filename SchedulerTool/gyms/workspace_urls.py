from django.urls import path

from schedule import views as schedule_views
from . import views as gym_views

app_name = 'gym_workspace'

urlpatterns = [
    path('', schedule_views.my_schedule_view, name='my_schedule'),
    path('home/', schedule_views.owner_home_view, name='owner_home'),
    path('home/add-class/check/', schedule_views.owner_add_class_check_view, name='owner_add_class_check'),
    path('home/add-class/', schedule_views.owner_add_class_view, name='owner_add_class'),
    path('my-classes/', schedule_views.my_classes_view, name='my_classes'),
    path('available/', schedule_views.available_classes_view, name='available_classes'),
    path('schedule/', schedule_views.full_schedule_view, name='full_schedule'),
    path('schedule/bulk-assign/', schedule_views.admin_bulk_assign_view, name='admin_bulk_assign'),
    path('past-schedules/', schedule_views.past_schedules_view, name='past_schedules'),
    path('ai-assistant/', schedule_views.ai_assistant_view, name='ai_assistant'),
    path('ai-assistant/analyze/', schedule_views.ai_analyze_view, name='ai_analyze'),
    path('ai-assistant/dismiss/', schedule_views.ai_dismiss_recommendation_view, name='ai_dismiss'),
    path('ai-assistant/apply/', schedule_views.ai_apply_recommendation_view, name='ai_apply'),
    path('ai-assistant/ask/', schedule_views.ai_ask_view, name='ai_ask'),
    path('class/<int:class_id>/release/<int:slot_index>/', schedule_views.release_class_view, name='release_class'),
    path('class/<int:class_id>/open-to-release/<int:slot_index>/', schedule_views.toggle_open_to_release_view, name='toggle_open_to_release'),
    path('class/<int:class_id>/claim/<int:slot_index>/', schedule_views.claim_class_view, name='claim_class'),
    path('class/<int:class_id>/assign/<int:slot_index>/', schedule_views.admin_assign_coach_view, name='admin_assign_coach'),
    path('api/version/', schedule_views.api_schedule_version, name='api_version'),
    # Isolated Gym Admin workspace routes
    path('manage/', gym_views.gym_admin_dashboard_view, name='admin_dashboard'),
    path('manage/coaches/', gym_views.gym_admin_coaches_view, name='admin_coaches'),
    path('manage/coaches/invite/', gym_views.gym_admin_invite_coach_view, name='admin_invite_coach'),
    path('manage/coaches/<int:membership_id>/update/', gym_views.gym_admin_member_update_view, name='admin_member_update'),
    path('manage/templates/', gym_views.gym_admin_templates_view, name='admin_templates'),
    path('manage/templates/<int:template_id>/delete/', gym_views.gym_admin_template_delete_view, name='admin_template_delete'),
    path('manage/classes/', gym_views.gym_admin_classes_view, name='admin_classes'),
    path('manage/branding/', gym_views.gym_admin_branding_view, name='admin_branding'),
]
