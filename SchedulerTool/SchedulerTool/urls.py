from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'O&B Scheduler Admin'
admin.site.site_title = 'O&B Scheduler Admin'
admin.site.index_title = 'Gym Schedule & Coach Management'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('platform/', include('platform_dashboard.urls')),
    path('accounts/', include('accounts.urls')),
    path('g/<slug:gym_slug>/', include(('gyms.workspace_urls', 'gym_workspace'), namespace='gym_workspace')),
    path('', include('gyms.urls')),
    path('', include('schedule.urls')),
]
