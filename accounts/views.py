from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import LoginForm, RegisterForm
from .models import UserProfile


def showroom_view(request):
    """Public Fortuner Motors showroom page accessible without authentication."""
    featured_models = [
        {
            'name': 'Fortuner Apex GT',
            'tag': 'FLAGSHIP SUV',
            'power': '420 HP · Twin-Turbo V6',
            'acceleration': '4.6s 0–100 km/h',
            'price': '$68,900',
            'description': 'Precision-tuned adaptive suspension with carbon-ceramic braking and midnight forged alloys.',
        },
        {
            'name': 'Fortuner Volt-R',
            'tag': 'HYBRID PERFORMANCE',
            'power': '365 HP · E-Torque AWD',
            'acceleration': '5.1s 0–100 km/h',
            'price': '$59,400',
            'description': 'Instant electric torque paired with long-range grand touring efficiency and panoramic cockpit.',
        },
        {
            'name': 'Fortuner Trail Edition',
            'tag': 'ALL-TERRAIN',
            'power': '340 HP · 4x4 Lock',
            'acceleration': '5.8s 0–100 km/h',
            'price': '$54,200',
            'description': 'Reinforced underbody armor, multi-terrain crawl control, and expedition-grade cabin.',
        },
    ]
    return render(request, 'accounts/showroom.html', {'featured_models': featured_models})


def register_view(request):
    """Handle new member registration using Django Forms, User, and UserProfile."""
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            full_name = form.cleaned_data['full_name']
            name_parts = full_name.split(None, 1)
            first_name = name_parts[0]
            last_name = name_parts[1] if len(name_parts) > 1 else ''

            with transaction.atomic():
                user = User.objects.create_user(
                    username=form.cleaned_data['username'],
                    email=form.cleaned_data['email'],
                    password=form.cleaned_data['password'],
                    first_name=first_name,
                    last_name=last_name,
                )
                UserProfile.objects.create(
                    user=user,
                    full_name=full_name,
                    phone_number=form.cleaned_data['phone_number'],
                )

            messages.success(request, 'Registration successful! Sign in to access your Fortuner Motors garage.')
            return redirect('login')
        messages.error(request, 'Please correct the highlighted errors below.')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    """Authenticate by username or email, with remember-me session expiry."""
    if request.user.is_authenticated:
        return redirect('dashboard')

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            identifier = form.cleaned_data['username_or_email'].strip()
            password = form.cleaned_data['password']
            remember_me = form.cleaned_data['remember_me']

            lookup_user = (
                User.objects.filter(username__iexact=identifier).first()
                or User.objects.filter(email__iexact=identifier).first()
            )
            auth_username = lookup_user.username if lookup_user else identifier
            user = authenticate(request, username=auth_username, password=password)

            if user is not None:
                login(request, user)
                request.session.set_expiry(1209600 if remember_me else 0)
                messages.success(request, f'Welcome back, {user.username}.')

                if next_url and url_has_allowed_host_and_scheme(
                    next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
                ):
                    return redirect(next_url)
                return redirect('dashboard')

            messages.error(request, 'Invalid username/email or password.')
    else:
        form = LoginForm()

    return render(request, 'accounts/login.html', {'form': form, 'next': next_url})


@login_required(login_url='login')
def dashboard_view(request):
    """Protected member garage/dashboard."""
    profile = getattr(request.user, 'profile', None)
    return render(request, 'accounts/dashboard.html', {'profile': profile})


def logout_view(request):
    """Log out the current user via POST and redirect to the showroom."""
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been signed out of Fortuner Motors.')
    return redirect('showroom')
