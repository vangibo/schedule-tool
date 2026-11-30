from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .models import CoachProfile
from .services import consume_login_token, get_or_create_coach_by_email, issue_login_token


def login_view(request):
    if request.user.is_authenticated:
        return redirect('schedule:my_schedule')

    error = ''
    info = ''
    email_value = ''

    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        action = request.POST.get('action', 'signin')
        email_value = identifier

        # Magic-link / 15-minute single-use token flow
        if action == 'magic_link':
            try:
                validate_email(identifier)
            except ValidationError:
                error = 'Please enter a valid email address to receive a sign-in link.'
            else:
                user, created = get_or_create_coach_by_email(identifier, password=password or None)
                ok, err = issue_login_token(request, user)
                if ok:
                    info = (
                        'New coach account created! Check your email for a single-use sign-in link (expires in 15 minutes).'
                        if created
                        else 'Check your email for your single-use sign-in link (expires in 15 minutes).'
                    )
                else:
                    error = err or 'Could not send sign-in email.'
        else:
            # Standard Email/Username + Password flow
            if '@' in identifier:
                matched_user = User.objects.filter(email__iexact=identifier).first()
                if matched_user is None:
                    matched_user = User.objects.filter(username__iexact=identifier).first()

                if matched_user is None:
                    # New email -> auto-create User + Coach and send 15-min single-use token
                    try:
                        validate_email(identifier)
                    except ValidationError:
                        error = 'Please enter a valid email address.'
                    else:
                        if not password:
                            error = 'Please enter a password to create your new coach account.'
                        else:
                            user, _ = get_or_create_coach_by_email(identifier, password=password)
                            ok, err = issue_login_token(request, user)
                            if ok:
                                info = 'New coach account created! Check your email for your single-use sign-in link (expires in 15 minutes).'
                            else:
                                error = err or 'Account created, but email could not be sent.'
                else:
                    user = authenticate(request, username=matched_user.username, password=password)
                    if user is not None:
                        login(request, user)
                        return redirect('schedule:my_schedule')
                    error = 'Invalid email or password.'
            else:
                user = authenticate(request, username=identifier.lower(), password=password)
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
            'info': info,
            'email_value': email_value,
            'coaches': coaches,
            'show_quick_login': settings.DEBUG,
        },
    )


def verify_token_view(request, token):
    """Consume a single-use 15-minute login token and sign the user in."""
    user, error = consume_login_token(token)
    if user is not None:
        login(request, user)
        messages.success(request, 'Signed in successfully!')
        return redirect('schedule:my_schedule')

    messages.error(request, error or 'Invalid or expired sign-in link.')
    return redirect('accounts:login')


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
