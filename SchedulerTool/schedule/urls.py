from django.urls import path
from . import views

app_name = 'schedule'

urlpatterns = [
    path('', views.my_schedule_view, name='my_schedule'),
    path('home/', views.owner_home_view, name='owner_home'),
    path('home/add-class/check/', views.owner_add_class_check_view, name='owner_add_class_check'),
    path('home/add-class/', views.owner_add_class_view, name='owner_add_class'),
    path('home/create-next-week/', views.create_next_week_schedule_view, name='create_next_week_schedule'),
    path('my-classes/', views.my_classes_view, name='my_classes'),
    path('available/', views.available_classes_view, name='available_classes'),
    path('schedule/', views.full_schedule_view, name='full_schedule'),
    path('schedule/bulk-assign/', views.admin_bulk_assign_view, name='admin_bulk_assign'),
    path('past-schedules/', views.past_schedules_view, name='past_schedules'),
    path('ai-assistant/', views.ai_assistant_view, name='ai_assistant'),
    path('ai-assistant/analyze/', views.ai_analyze_view, name='ai_analyze'),
    path('ai-assistant/dismiss/', views.ai_dismiss_recommendation_view, name='ai_dismiss'),
    path('ai-assistant/apply/', views.ai_apply_recommendation_view, name='ai_apply'),
    path('ai-assistant/ask/', views.ai_ask_view, name='ai_ask'),
    path('time-off/', views.time_off_view, name='time_off'),
    path('class/<int:class_id>/release/<int:slot_index>/', views.release_class_view, name='release_class'),
    path('class/<int:class_id>/open-to-release/<int:slot_index>/', views.toggle_open_to_release_view, name='toggle_open_to_release'),
    path('class/<int:class_id>/claim/<int:slot_index>/', views.claim_class_view, name='claim_class'),
    path('class/<int:class_id>/assign/<int:slot_index>/', views.admin_assign_coach_view, name='admin_assign_coach'),
    path('class/<int:class_id>/required-coaches/', views.admin_toggle_required_coaches_view, name='admin_toggle_required_coaches'),
    path('api/version/', views.api_schedule_version, name='api_version'),
]
