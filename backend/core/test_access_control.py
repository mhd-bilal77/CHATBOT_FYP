"""Only admins may upload, edit or delete notes and past papers (website test, 2026-12-20: a student,
or anyone at all, could). Reading, the chatbot and paper generation stay open to students."""
import uuid
from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from rest_framework.test import APITestCase

from core.models import Profile

PASSWORD = 'Fixture-pass-123'


def make_user(email, role):
    user = User.objects.create_user(username=email, email=email, password=PASSWORD)
    Profile.objects.create(user=user, role=role, class_name='9th' if role == 'Student' else '')
    return user


class AccessControlTests(APITestCase):
    def setUp(self):
        make_user('admin@example.test', 'Admin')
        make_user('student@example.test', 'Student')

    def login(self, email):
        res = self.client.post('/api/login/', {'email': email, 'password': PASSWORD}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertIn('token', res.data)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + res.data['token'])
        return res.data['token']

    def writes(self):
        missing = uuid.uuid4()
        return [
            ('post', '/api/notes/upload/'),
            ('put', f'/api/notes/{missing}/'),
            ('delete', f'/api/notes/{missing}/'),
            ('post', '/api/past-papers/upload/'),
            ('put', f'/api/past-papers/{missing}/'),
            ('delete', f'/api/past-papers/{missing}/'),
        ]

    def test_anyone_not_logged_in_is_refused(self):
        for method, url in self.writes():
            with self.subTest(method=method, url=url):
                self.assertEqual(getattr(self.client, method)(url, {}).status_code, 401)

    def test_students_are_refused(self):
        self.login('student@example.test')
        for method, url in self.writes():
            with self.subTest(method=method, url=url):
                self.assertEqual(getattr(self.client, method)(url, {}).status_code, 403)

    def test_admins_get_through(self):
        self.login('admin@example.test')
        for method, url in self.writes():
            with self.subTest(method=method, url=url):
                # past the permission check: an empty upload is invalid (400), an unknown id is 404
                self.assertIn(getattr(self.client, method)(url, {}).status_code, (400, 404))

    def test_a_made_up_token_is_refused(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token not-a-real-token')
        self.assertEqual(self.client.post('/api/notes/upload/', {}).status_code, 401)

    def test_logout_ends_the_token(self):
        self.login('admin@example.test')
        self.assertEqual(self.client.post('/api/logout/').status_code, 204)
        self.assertEqual(self.client.post('/api/notes/upload/', {}).status_code, 401)

    def test_reading_stays_open(self):
        self.assertEqual(self.client.get('/api/notes/').status_code, 200)
        self.assertEqual(self.client.get('/api/past-papers/').status_code, 200)


class SignupRoleTests(APITestCase):
    def signup(self, role):
        return self.client.post('/api/signup/', {
            'email': f'{role.lower()}@example.test', 'password': PASSWORD,
            'firstName': 'A', 'lastName': 'B', 'role': role, 'class_name': '9th'}, format='json')

    def test_sign_up_cannot_create_an_admin(self):
        self.assertEqual(self.signup('Admin').status_code, 400)
        self.assertFalse(User.objects.filter(username='admin@example.test').exists())

    def test_students_can_still_sign_up(self):
        self.assertEqual(self.signup('Student').status_code, 201)
        self.assertEqual(Profile.objects.get(user__username='student@example.test').role, 'Student')


class MakeAdminCommandTests(APITestCase):
    def test_promotes_an_existing_account(self):
        make_user('teacher@example.test', 'Student')
        call_command('make_admin', 'teacher@example.test', stdout=StringIO())
        profile = Profile.objects.get(user__username='teacher@example.test')
        self.assertEqual(profile.role, 'Admin')
        self.assertEqual(profile.class_name, '')

    def test_unknown_email_is_an_error(self):
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError):
            call_command('make_admin', 'nobody@example.test', stdout=StringIO())
