from zoneinfo import available_timezones

from django import forms

from gyms.models import Gym, GymSubscription

COMMON_TIMEZONES = [
    ('America/Los_Angeles', 'America/Los_Angeles (Pacific)'),
    ('America/Denver', 'America/Denver (Mountain)'),
    ('America/Chicago', 'America/Chicago (Central)'),
    ('America/New_York', 'America/New_York (Eastern)'),
    ('America/Vancouver', 'America/Vancouver'),
    ('America/Toronto', 'America/Toronto'),
    ('Europe/London', 'Europe/London'),
    ('Australia/Sydney', 'Australia/Sydney'),
    ('UTC', 'UTC'),
]


class GymOnboardingForm(forms.Form):
    # Section 1: Business Information
    name = forms.CharField(max_length=120, label='Business / Display Name')
    contact_email = forms.EmailField(label='Gym Contact Email')
    phone_number = forms.CharField(max_length=32, label='Gym Phone Number')
    website = forms.URLField(required=False, label='Website (optional)')
    country = forms.CharField(max_length=80, initial='Canada')
    province_state = forms.CharField(max_length=80, label='Province / State')
    city = forms.CharField(max_length=80)
    address = forms.CharField(max_length=200, label='Business Address')
    postal_code = forms.CharField(max_length=24, label='Postal / ZIP Code')

    # Section 2: Branding Defaults
    app_title = forms.CharField(max_length=80, required=False, label='Workspace App Title')
    tagline = forms.CharField(max_length=120, required=False, label='Tagline (optional)')
    primary_color = forms.CharField(max_length=16, initial='#1e293b', required=False)
    secondary_color = forms.CharField(max_length=16, initial='#0f172a', required=False)
    accent_color = forms.CharField(max_length=16, initial='#2563eb', required=False)

    # Section 3: Primary Administrator
    admin_first_name = forms.CharField(max_length=80, label='First Name')
    admin_last_name = forms.CharField(max_length=80, label='Last Name')
    admin_email = forms.EmailField(label='Email Address')
    admin_phone = forms.CharField(max_length=24, required=False, label='Phone Number (optional)')

    # Section 4: Gym Configuration
    location_count = forms.IntegerField(min_value=1, max_value=50, initial=1, label='Number of Locations')
    default_coaches_per_class = forms.IntegerField(min_value=1, max_value=10, initial=2, label='Default Coaches Required per Class')
    enable_shift_releases = forms.BooleanField(required=False, initial=True, label='Enable Coach Shift Releases')
    enable_shift_claims = forms.BooleanField(required=False, initial=True, label='Enable Shift Claims')
    require_claim_approval = forms.BooleanField(required=False, initial=False, label='Require Admin Approval for Shift Claims')
    min_release_notice_hours = forms.IntegerField(min_value=0, max_value=168, initial=0, label='Minimum Notice Period (Hours)')
    operating_hours = forms.CharField(
        max_length=200,
        required=False,
        initial='Mon–Fri 5:30 AM – 7:30 PM, Sat–Sun 7:30 AM – 12:30 PM',
        label='Default Operating Hours',
    )
    timezone = forms.ChoiceField(choices=COMMON_TIMEZONES, initial='America/Los_Angeles', label='Time Zone')
    default_class_categories = forms.CharField(
        max_length=255,
        required=False,
        initial='Cardio, Strength, Hybrid',
        label='Default Class Categories (comma-separated)',
    )

    # Section 5: Subscription & Initial Status
    subscription_plan = forms.ChoiceField(choices=GymSubscription.PLAN_CHOICES, initial=GymSubscription.PLAN_STARTER)
    subscription_status = forms.ChoiceField(choices=GymSubscription.STATUS_CHOICES, initial=GymSubscription.STATUS_TRIAL)
    monthly_price_cents = forms.IntegerField(min_value=0, required=False, label='Monthly Price (cents, optional)')
    initial_status = forms.ChoiceField(
        choices=[
            (Gym.STATUS_PENDING_SETUP, 'Pending Setup (until primary admin accepts invite)'),
            (Gym.STATUS_ACTIVE, 'Active immediately'),
        ],
        initial=Gym.STATUS_PENDING_SETUP,
        label='Initial Account Status',
    )


class GymEditForm(forms.ModelForm):
    class Meta:
        model = Gym
        fields = [
            'name',
            'status',
            'contact_email',
            'phone_number',
            'website',
            'country',
            'province_state',
            'city',
            'address',
            'postal_code',
        ]


class GymSubscriptionForm(forms.ModelForm):
    class Meta:
        model = GymSubscription
        fields = ['plan', 'status', 'monthly_price_cents', 'billing_notes']
