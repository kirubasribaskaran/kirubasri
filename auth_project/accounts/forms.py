import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import UserProfile

User = get_user_model()


class LoginForm(forms.Form):
    identity = forms.CharField(
        label='Username or email',
        max_length=254,
        widget=forms.TextInput(attrs={
            'autocomplete': 'username',
            'placeholder': 'Username or email address',
            'autofocus': True,
        }),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'current-password',
            'placeholder': 'Enter your password',
        }),
    )
    remember_me = forms.BooleanField(required=False)


class RegistrationForm(forms.Form):
    full_name = forms.CharField(
        label='Full name',
        max_length=150,
        widget=forms.TextInput(attrs={
            'autocomplete': 'name',
            'placeholder': 'Your full name',
        }),
    )
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'autocomplete': 'username',
            'placeholder': 'Choose a username',
        }),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'autocomplete': 'email',
            'placeholder': 'you@example.com',
        }),
    )
    phone_number = forms.CharField(
        label='Phone number',
        max_length=32,
        widget=forms.TelInput(attrs={
            'autocomplete': 'tel',
            'placeholder': '+1 (555) 123-4567',
        }),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'placeholder': 'Create a strong password',
        }),
    )
    confirm_password = forms.CharField(
        label='Confirm password',
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'placeholder': 'Enter your password again',
        }),
    )

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError('That username is already in use.')
        return username

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('An account with this email already exists.')
        return email

    def clean_phone_number(self):
        phone_number = self.cleaned_data['phone_number'].strip()
        if not re.fullmatch(r'\+?[0-9][0-9\s().-]{6,30}', phone_number):
            raise ValidationError('Enter a valid phone number.')
        return phone_number

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirmation = cleaned_data.get('confirm_password')

        if password and confirmation and password != confirmation:
            self.add_error('confirm_password', 'Passwords do not match.')

        if password:
            full_name = cleaned_data.get('full_name', '').strip()
            name_parts = full_name.split(maxsplit=1)
            user = User(
                username=cleaned_data.get('username', ''),
                email=cleaned_data.get('email', ''),
                first_name=name_parts[0] if name_parts else '',
                last_name=name_parts[1] if len(name_parts) > 1 else '',
            )
            try:
                validate_password(password, user=user)
            except ValidationError as error:
                self.add_error('password', error)

        return cleaned_data

    @transaction.atomic
    def save(self):
        full_name = self.cleaned_data['full_name'].strip()
        name_parts = full_name.split(maxsplit=1)
        user = User.objects.create_user(
            username=self.cleaned_data['username'],
            email=self.cleaned_data['email'],
            password=self.cleaned_data['password'],
            first_name=name_parts[0] if name_parts else '',
            last_name=name_parts[1] if len(name_parts) > 1 else '',
        )
        UserProfile.objects.create(
            user=user,
            phone_number=self.cleaned_data['phone_number'],
        )
        return user
