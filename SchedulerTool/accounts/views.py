from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from gyms.models import Gym, GymInvitation
from gyms.tenancy import SESSION_ACTIVE_GYM_KEY, get_user_active_memberships
from .models import CoachProfile
from .services import (
    accept_gym_invitation,
    consume_login_token,
    get_or_create_coach_by_email,
    is_user_approved,
    issue_login_token,
    register_coach_account,
)


def _post_login_redirect(request, user):
    memberships = list(get_user_active_memberships(user))
    if user.is_superuser and not memberships:
        return redirect('platform_dashboard:overview')
    if len(memberships) == 1:
        gym = memberships[0].gym
        request.session[SESSION_ACTIVE_GYM_KEY] = gym.slug
        return redirect('gym_workspace:my_schedule', gym_slug=gym.slug)
    if len(memberships) > 1:
        return redirect('accounts:workspaces')
    return redirect('schedule:my_schedule')

PENDING_APPROVAL_MSG = (
    'Your account is pending approval by the gym owner/admin. '
    'You will be able to sign in and claim classes once approved.'
)


def login_view(request):
    requested_tab = request.GET.get('tab', '').strip()
    if request.user.is_authenticated:
        if requested_tab == 'register' or request.POST.get('action') == 'register':
            logout(request)
        elif is_user_approved(request.user):
            return _post_login_redirect(request, request.user)
        else:
            logout(request)

    error = ''
    info = ''
    active_tab = 'register' if requested_tab == 'register' else 'signin'
    email_value = ''
    reg_username = ''
    reg_email = ''

    if request.method == 'POST':
        action = request.POST.get('action', 'signin')

        if action == 'register':
            active_tab = 'register'
            reg_username = request.POST.get('reg_username', '').strip()
            reg_email = request.POST.get('reg_email', '').strip()
            reg_phone = request.POST.get('reg_phone', '').strip()
            reg_gym = request.POST.get('reg_gym', '').strip() or request.GET.get('gym', '').strip()
            reg_password = request.POST.get('reg_password', '')

            try:
                validate_email(reg_email)
            except ValidationError:
                error = 'Please enter a valid email address.'
            else:
                if not reg_password:
                    error = 'Please enter a password.'
                else:
                    user, reg_err = register_coach_account(
                        reg_username,
                        reg_email,
                        reg_password,
                        phone_number=reg_phone,
                        gym_slug=reg_gym,
                    )
                    if reg_err:
                        error = reg_err
                    else:
                        info = f'Account "{user.username}" created! {PENDING_APPROVAL_MSG}'
                        reg_username = ''
                        reg_email = ''
        elif action == 'magic_link':
            identifier = request.POST.get('username', '').strip()
            password = request.POST.get('password', '')
            email_value = identifier
            try:
                validate_email(identifier)
            except ValidationError:
                error = 'Please enter a valid email address to receive a sign-in link.'
            else:
                user, created = get_or_create_coach_by_email(identifier, password=password or None)
                if not is_user_approved(user):
                    info = (
                        f'Account created for {user.email}. {PENDING_APPROVAL_MSG}'
                        if created
                        else PENDING_APPROVAL_MSG
                    )
                else:
                    ok, err = issue_login_token(request, user)
                    if ok:
                        info = 'Check your email for your single-use sign-in link (expires in 15 minutes).'
                    else:
                        error = err or 'Could not send sign-in email.'
        else:
            identifier = request.POST.get('username', '').strip()
            password = request.POST.get('password', '')
            email_value = identifier

            matched_user = (
                User.objects.filter(email__iexact=identifier).first()
                if '@' in identifier
                else User.objects.filter(username=identifier).first() or User.objects.filter(username__iexact=identifier).first()
            )

            if matched_user is None:
                error = 'Invalid username/email or password. Need an account? Switch to "Create Account".'
            else:
                user = authenticate(request, username=matched_user.username, password=password)
                if user is not None:
                    if not is_user_approved(user):
                        error = PENDING_APPROVAL_MSG
                    else:
                        login(request, user)
                        return _post_login_redirect(request, user)
                else:
                    error = 'Invalid username/email or password.'

    coaches = (
        CoachProfile.objects.filter(role=CoachProfile.ROLE_COACH, is_approved=True).select_related('user')
        if settings.DEBUG
        else CoachProfile.objects.none()
    )
    active_gyms = list(Gym.objects.filter(status=Gym.STATUS_ACTIVE).order_by('name'))
    selected_gym_slug = request.POST.get('reg_gym', '').strip() or request.GET.get('gym', '').strip()
    return render(
        request,
        'accounts/login.html',
        {
            'error': error,
            'info': info,
            'active_tab': active_tab,
            'email_value': email_value,
            'reg_username': reg_username,
            'reg_email': reg_email,
            'coaches': coaches,
            'show_quick_login': settings.DEBUG,
            'active_gyms': active_gyms,
            'selected_gym_slug': selected_gym_slug,
        },
    )


def verify_token_view(request, token):
    """Consume a single-use 15-minute login token and sign the user in."""
    user, error = consume_login_token(token)
    if user is not None:
        login(request, user)
        messages.success(request, 'Signed in successfully!')
        return _post_login_redirect(request, user)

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
    if not is_user_approved(user):
        messages.error(request, PENDING_APPROVAL_MSG)
        return redirect('accounts:login')
    login(request, user)
    return redirect('schedule:my_schedule')


@require_POST
def logout_view(request):
    logout(request)
    return redirect('accounts:login')


def accept_invitation_view(request, token):
    """Branded invitation acceptance for new or existing users without duplicate accounts."""
    invitation = get_object_or_404(GymInvitation.objects.select_related('gym', 'gym__branding'), token=token)
    request.gym = invitation.gym

    if not invitation.is_valid:
        return render(
            request,
            'accounts/accept_invite.html',
            {'invitation': invitation, 'expired_or_used': True},
            status=410,
        )

    existing_user = User.objects.filter(email__iexact=invitation.email).first()
    error = ''

    if request.method == 'POST':
        if existing_user is not None:
            if request.user.is_authenticated and request.user.pk == existing_user.pk:
                verified_user = existing_user
            else:
                password = request.POST.get('password', '')
                verified_user = authenticate(request, username=existing_user.username, password=password)
                if verified_user is None:
                    error = 'Incorrect password for your existing account.'
                    verified_user = None

            if verified_user is not None:
                user, err = accept_gym_invitation(invitation, existing_user=verified_user)
                if err:
                    error = err
                else:
                    login(request, user)
                    request.session[SESSION_ACTIVE_GYM_KEY] = invitation.gym.slug
                    messages.success(request, f'Welcome to {invitation.gym.name}!')
                    return redirect('gym_workspace:my_schedule', gym_slug=invitation.gym.slug)
        else:
            username = request.POST.get('username', '').strip()
            password = request.POST.get('password', '')
            password_confirm = request.POST.get('password_confirm', '')
            if password != password_confirm:
                error = 'Passwords do not match.'
            else:
                user, err = accept_gym_invitation(invitation, username=username, password=password)
                if err:
                    error = err
                else:
                    login(request, user)
                    request.session[SESSION_ACTIVE_GYM_KEY] = invitation.gym.slug
                    messages.success(request, f'Account created! Welcome to {invitation.gym.name}.')
                    return redirect('gym_workspace:my_schedule', gym_slug=invitation.gym.slug)

    suggested_username = (invitation.first_name or invitation.email.split('@')[0]).lower().replace(' ', '')
    return render(
        request,
        'accounts/accept_invite.html',
        {
            'invitation': invitation,
            'existing_user': existing_user,
            'is_same_logged_in_user': bool(
                existing_user and request.user.is_authenticated and request.user.pk == existing_user.pk
            ),
            'suggested_username': suggested_username,
            'error': error,
        },
    )


@login_required
def workspaces_view(request):
    """Secure workspace selector for users belonging to multiple gyms."""
    memberships = list(get_user_active_memberships(request.user))
    if len(memberships) == 1 and not request.user.is_superuser:
        gym = memberships[0].gym
        request.session[SESSION_ACTIVE_GYM_KEY] = gym.slug
        return redirect('gym_workspace:my_schedule', gym_slug=gym.slug)

    return render(
        request,
        'accounts/workspaces.html',
        {'memberships': memberships},
    )
