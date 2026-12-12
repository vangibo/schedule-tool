from django.urls import path

from . import views

app_name = 'gyms'

urlpatterns = [
    path('switch/<slug:gym_slug>/', views.switch_gym_view, name='switch_gym'),
    path('manage/', views.gym_admin_dashboard_view, name='admin_dashboard'),
    path('manage/coaches/', views.gym_admin_coaches_view, name='admin_coaches'),
    path('manage/coaches/invite/', views.gym_admin_invite_coach_view, name='admin_invite_coach'),
    path('manage/coaches/<int:membership_id>/update/', views.gym_admin_member_update_view, name='admin_member_update'),
    path('manage/templates/', views.gym_admin_templates_view, name='admin_templates'),
    path('manage/templates/<int:template_id>/delete/', views.gym_admin_template_delete_view, name='admin_template_delete'),
    path('manage/classes/', views.gym_admin_classes_view, name='admin_classes'),
    path('manage/availability/', views.gym_admin_availability_view, name='admin_availability'),
    path('manage/branding/', views.gym_admin_branding_view, name='admin_branding'),
]
