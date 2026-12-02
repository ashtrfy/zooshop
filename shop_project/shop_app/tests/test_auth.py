from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .helpers import PASSWORD, make_user


class RegistrationTests(TestCase):
    def test_register_creates_user(self):  # ТК-1.1
        response = self.client.post(reverse('register'), {
            'username': 'newuser', 'password1': PASSWORD, 'password2': PASSWORD,
        })
        self.assertRedirects(response, reverse('catalog'))
        self.assertTrue(User.objects.filter(username='newuser').exists())
        self.assertIn('_auth_user_id', self.client.session)

    def test_password_is_stored_as_hash(self):
        self.client.post(reverse('register'), {
            'username': 'newuser', 'password1': PASSWORD, 'password2': PASSWORD,
        })
        user = User.objects.get(username='newuser')
        self.assertNotEqual(user.password, PASSWORD)
        self.assertTrue(user.check_password(PASSWORD))

    def test_register_password_mismatch(self):  # ТК-1.2
        response = self.client.post(reverse('register'), {
            'username': 'user2', 'password1': PASSWORD, 'password2': PASSWORD + '1',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='user2').exists())

    def test_register_numeric_password_rejected(self):
        response = self.client.post(reverse('register'), {
            'username': 'user3', 'password1': '12345678', 'password2': '12345678',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='user3').exists())


class LoginTests(TestCase):
    def setUp(self):
        make_user('user1')

    def test_login_success(self):  # ТК-1.3
        response = self.client.post(reverse('login'), {'username': 'user1', 'password': PASSWORD})
        self.assertRedirects(response, reverse('catalog'))
        self.assertIn('_auth_user_id', self.client.session)

    def test_login_wrong_password(self):  # ТК-1.4
        response = self.client.post(reverse('login'), {'username': 'user1', 'password': 'wrong'})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout_closes_session(self):  # ТК-1.5
        self.client.login(username='user1', password=PASSWORD)
        self.client.get(reverse('logout'))
        self.assertNotIn('_auth_user_id', self.client.session)
        response = self.client.get(reverse('orders'))
        self.assertRedirects(response, reverse('login'))
