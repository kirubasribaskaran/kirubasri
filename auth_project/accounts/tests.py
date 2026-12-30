from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import UserProfile

User = get_user_model()


class AuthenticationFlowTests(TestCase):
    def registration_data(self, **overrides):
        data = {
            'full_name': 'Jordan Morgan',
            'username': 'jordanm',
            'email': 'jordan@example.com',
            'phone_number': '+1 (555) 234-5678',
            'password': 'VividRoad!Secure482',
            'confirm_password': 'VividRoad!Secure482',
        }
        data.update(overrides)
        return data

    def create_user(self, **overrides):
        data = {
            'username': 'existing',
            'email': 'existing@example.com',
            'password': 'VividRoad!Secure482',
        }
        data.update(overrides)
        return User.objects.create_user(**data)

    def test_registration_creates_hashed_user_and_phone_profile(self):
        response = self.client.post(
            reverse('register'),
            self.registration_data(),
        )

        self.assertRedirects(response, reverse('login'))
        user = User.objects.get(username='jordanm')
        self.assertEqual(user.get_full_name(), 'Jordan Morgan')
        self.assertEqual(user.email, 'jordan@example.com')
        self.assertTrue(user.check_password('VividRoad!Secure482'))
        self.assertNotEqual(user.password, 'VividRoad!Secure482')
        self.assertEqual(user.profile.phone_number, '+1 (555) 234-5678')
        self.assertIsInstance(user.profile, UserProfile)

    def test_registration_rejects_duplicate_username_and_email(self):
        self.create_user()

        username_response = self.client.post(
            reverse('register'),
            self.registration_data(username='EXISTING'),
        )
        self.assertContains(username_response, 'username is already in use')

        email_response = self.client.post(
            reverse('register'),
            self.registration_data(email='EXISTING@example.com'),
        )
        self.assertContains(email_response, 'email already exists')
        self.assertEqual(User.objects.count(), 1)

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse('register'),
            self.registration_data(confirm_password='DifferentRoad!881'),
        )

        self.assertContains(response, 'Passwords do not match')
        self.assertFalse(User.objects.filter(username='jordanm').exists())

    def test_login_accepts_username_or_email_and_remember_session(self):
        self.create_user()

        username_response = self.client.post(reverse('login'), {
            'identity': 'existing',
            'password': 'VividRoad!Secure482',
            'remember_me': 'on',
        })
        self.assertRedirects(username_response, reverse('dashboard'))
        self.assertEqual(
            self.client.session.get_expiry_age(),
            60 * 60 * 24 * 14,
        )

        self.client.post(reverse('logout'))
        email_response = self.client.post(reverse('login'), {
            'identity': 'EXISTING@example.com',
            'password': 'VividRoad!Secure482',
        })
        self.assertRedirects(email_response, reverse('dashboard'))
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    def test_invalid_credentials_do_not_authenticate(self):
        self.create_user()

        response = self.client.post(reverse('login'), {
            'identity': 'existing',
            'password': 'not-the-password',
        })

        self.assertContains(response, 'credentials did not match')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_dashboard_requires_login_and_showroom_is_public(self):
        dashboard_response = self.client.get(reverse('dashboard'))
        self.assertRedirects(
            dashboard_response,
            f'{reverse("login")}?next={reverse("dashboard")}',
        )
        self.assertEqual(self.client.get(reverse('showroom')).status_code, 200)

    def test_logout_clears_session_and_requires_post(self):
        self.create_user()
        self.client.login(username='existing', password='VividRoad!Secure482')

        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        response = self.client.post(reverse('logout'))

        self.assertRedirects(response, reverse('showroom'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_form_enforces_csrf(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.get(reverse('login'))

        response = csrf_client.post(reverse('login'), {
            'identity': 'nobody',
            'password': 'incorrect',
        })

        self.assertEqual(response.status_code, 403)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_password_reset_sends_email_for_existing_account(self):
        self.create_user()

        response = self.client.post(reverse('password_reset'), {
            'email': 'existing@example.com',
        })

        self.assertRedirects(response, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('reset/', mail.outbox[0].body)


class AdminAccessTests(TestCase):
    def test_admin_requires_staff_authentication(self):
        response = self.client.get(reverse('admin:index'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('admin:login'), response.url)
