import re
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import UserProfile


class LoginForm(forms.Form):
    """Authentication form supporting username or email login."""

    username_or_email = forms.CharField(
        max_length=150,
        label='Username or Email',
        widget=forms.TextInput(attrs={
            'id': 'login-username',
            'placeholder': 'Enter username or email',
            'autocomplete': 'username',
            'class': 'fm-input',
        }),
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'id': 'login-password',
            'placeholder': 'Enter password',
            'autocomplete': 'current-password',
            'class': 'fm-input',
        }),
    )
    remember_me = forms.BooleanField(
        required=False,
        label='Remember me for 14 days',
        widget=forms.CheckboxInput(attrs={
            'id': 'remember-me',
            'class': 'fm-checkbox',
        }),
    )


class RegisterForm(forms.Form):
    """Registration form with full name, username, email, phone, and password confirmation."""

    full_name = forms.CharField(
        max_length=150,
        label='Full Name',
        widget=forms.TextInput(attrs={
            'id': 'reg-fullname',
            'placeholder': 'e.g. Aarav Sharma',
            'autocomplete': 'name',
            'class': 'fm-input',
        }),
    )
    username = forms.CharField(
        max_length=150,
        label='Username',
        widget=forms.TextInput(attrs={
            'id': 'reg-username',
            'placeholder': 'Choose a username',
            'autocomplete': 'username',
            'class': 'fm-input',
        }),
    )
    email = forms.EmailField(
        label='Email Address',
        widget=forms.EmailInput(attrs={
            'id': 'reg-email',
            'placeholder': 'you@fortunermotors.com',
            'autocomplete': 'email',
            'class': 'fm-input',
        }),
    )
    phone_number = forms.CharField(
        max_length=20,
        label='Phone Number',
        widget=forms.TextInput(attrs={
            'id': 'reg-phone',
            'placeholder': '+1 (555) 234-5678',
            'autocomplete': 'tel',
            'class': 'fm-input',
        }),
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'id': 'reg-password',
            'placeholder': 'Minimum 8 characters',
            'autocomplete': 'new-password',
            'class': 'fm-input',
        }),
    )
    confirm_password = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={
            'id': 'reg-confirm',
            'placeholder': 'Re-enter password',
            'autocomplete': 'new-password',
            'class': 'fm-input',
        }),
    )

    def clean_full_name(self):
        full_name = self.cleaned_data['full_name'].strip()
        if len(full_name) < 2:
            raise ValidationError('Please enter your full name.')
        return full_name

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if not re.match(r'^[a-zA-Z0-9._-]+$', username):
            raise ValidationError('Username may only contain letters, numbers, dots, underscores, and hyphens.')
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError('This username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('An account with this email already exists.')
        return email

    def clean_phone_number(self):
        raw_phone = self.cleaned_data['phone_number'].strip()
        normalized = re.sub(r'[\s\-()]+', '', raw_phone)
        if not re.match(r'^\+?[0-9]{7,15}$', normalized):
            raise ValidationError('Enter a valid phone number (7 to 15 digits).')
        if UserProfile.objects.filter(phone_number=normalized).exists():
            raise ValidationError('This phone number is already registered.')
        return normalized

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', 'Passwords do not match.')

        if password:
            temp_user = User(
                username=cleaned_data.get('username', ''),
                email=cleaned_data.get('email', ''),
                first_name=cleaned_data.get('full_name', ''),
            )
            try:
                validate_password(password, user=temp_user)
            except ValidationError as exc:
                self.add_error('password', exc)

        return cleaned_data
