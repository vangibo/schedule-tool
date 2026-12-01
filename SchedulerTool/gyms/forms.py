from django import forms
from django.contrib.auth.models import User

from schedule.models import ClassTemplate
from .models import GymBranding, GymConfiguration, GymMembership


class GymBrandingForm(forms.ModelForm):
    class Meta:
        model = GymBranding
        fields = ['app_title', 'tagline', 'logo_url', 'primary_color', 'secondary_color', 'accent_color']


class GymConfigurationForm(forms.ModelForm):
    class Meta:
        model = GymConfiguration
        fields = [
            'timezone',
            'default_coaches_per_class',
            'enable_shift_releases',
            'enable_shift_claims',
            'require_claim_approval',
            'min_release_notice_hours',
        ]


class InviteMemberForm(forms.Form):
    email = forms.EmailField(label='Email Address')
    first_name = forms.CharField(max_length=80, required=False, label='First Name')
    last_name = forms.CharField(max_length=80, required=False, label='Last Name')
    phone_number = forms.CharField(max_length=24, required=False, label='Phone (optional)')
    role = forms.ChoiceField(choices=GymMembership.ROLE_CHOICES, initial=GymMembership.ROLE_COACH)


class ClassTemplateForm(forms.ModelForm):
    class Meta:
        model = ClassTemplate
        fields = ['day_of_week', 'time_label', 'default_coach_1', 'default_coach_2']
        widgets = {
            'time_label': forms.TextInput(attrs={'placeholder': 'e.g. 5:30 AM'}),
        }

    def __init__(self, *args, gym=None, **kwargs):
        super().__init__(*args, **kwargs)
        if gym is not None:
            member_users = User.objects.filter(
                gym_memberships__gym=gym,
                gym_memberships__status=GymMembership.STATUS_ACTIVE,
            ).order_by('first_name', 'username')
            self.fields['default_coach_1'].queryset = member_users
            self.fields['default_coach_2'].queryset = member_users
