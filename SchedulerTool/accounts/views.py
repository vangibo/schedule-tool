from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .models import CoachProfile


def login_view(request):
    if request.user.is_authenticated:
        return redirect('schedule:my_schedule')

    error = ''
    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        if '@' in identifier:
            matched_user = User.objects.filter(email__iexact=identifier).first()
            auth_username = matched_user.username if matched_user else identifier
        else:
            auth_username = identifier.lower()

        user = authenticate(request, username=auth_username, password=password)
        if user is not None:
            login(request, user)
            return redirect('schedule:my_schedule')
        error = 'Invalid username/email or password.'

    coaches = (
        CoachProfile.objects.filter(role=CoachProfile.ROLE_COACH).select_related('user')
        if settings.DEBUG
        else CoachProfile.objects.none()
    )
    return render(
        request,
        'accounts/login.html',
        {
            'error': error,
            'coaches': coaches,
            'show_quick_login': settings.DEBUG,
        },
    )


@require_POST
def quick_login_view(request, username):
    """Convenience demo login — enabled only when DEBUG=True."""
    if not settings.DEBUG:
        return HttpResponseForbidden('Quick login is disabled in production.')

    user = User.objects.filter(username=username).first()
    if user is None:
        messages.error(request, 'Account not found.')
        return redirect('accounts:login')
    login(request, user)
    return redirect('schedule:my_schedule')


@require_POST
def logout_view(request):
    logout(request)
    return redirect('accounts:login')
