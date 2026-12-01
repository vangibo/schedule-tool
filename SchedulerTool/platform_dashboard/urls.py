from django.urls import path

from . import views

app_name = 'platform_dashboard'

urlpatterns = [
    path('', views.platform_overview_view, name='overview'),
    path('gyms/', views.platform_gyms_list_view, name='gyms_list'),
    path('gyms/new/', views.platform_gym_create_view, name='gym_create'),
    path('gyms/<slug:gym_slug>/', views.platform_gym_detail_view, name='gym_detail'),
    path('gyms/<slug:gym_slug>/edit/', views.platform_gym_edit_view, name='gym_edit'),
    path('gyms/<slug:gym_slug>/subscription/', views.platform_gym_subscription_view, name='gym_subscription'),
    path('gyms/<slug:gym_slug>/status/', views.platform_gym_status_view, name='gym_status'),
    path('settings/', views.platform_settings_view, name='settings'),
]
