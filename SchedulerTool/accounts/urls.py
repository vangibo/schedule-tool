from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('verify/<str:token>/', views.verify_token_view, name='verify_token'),
    path('quick-login/<str:username>/', views.quick_login_view, name='quick_login'),
    path('logout/', views.logout_view, name='logout'),
]
