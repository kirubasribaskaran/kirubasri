from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import LoginForm, RegistrationForm

User = get_user_model()

def register_view(request):
    form = RegistrationForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Your account is ready. Sign in to continue.')
        return redirect('login')

    return render(request, 'accounts/register.html', {'form': form})


def showroom_view(request):
    return render(request, 'accounts/showroom.html')


def login_view(request):
    form = LoginForm(request.POST if request.method == 'POST' else None)
    redirect_to = request.POST.get('next') or request.GET.get('next', '')
    if request.method == 'POST' and form.is_valid():
        identity = form.cleaned_data['identity'].strip()
        username = identity
        if '@' in identity:
            matching_users = User.objects.filter(email__iexact=identity)
            if matching_users.count() == 1:
                username = matching_users.get().get_username()
            elif matching_users.exists():
                username = None

        user = authenticate(
            request,
            username=username,
            password=form.cleaned_data['password'],
        ) if username else None

        if user:
            login(request, user)
            request.session.set_expiry(
                60 * 60 * 24 * 14 if form.cleaned_data['remember_me'] else 0
            )
            if url_has_allowed_host_and_scheme(
                redirect_to,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(redirect_to)
            return redirect('dashboard')

        messages.error(request, 'Those credentials did not match an account.')

    return render(
        request,
        'accounts/login.html',
        {'form': form, 'next': redirect_to},
    )


@login_required(login_url='login')
def dashboard_view(request):
    return render(request, 'accounts/dashboard.html')


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, 'You have been signed out.')
    return redirect('showroom')
