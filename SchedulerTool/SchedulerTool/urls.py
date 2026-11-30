from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'O&B Scheduler Admin'
admin.site.site_title = 'O&B Scheduler Admin'
admin.site.index_title = 'Gym Schedule & Coach Management'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('', include('schedule.urls')),
]
