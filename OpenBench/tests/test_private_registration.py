from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase

import OpenBench.views
from OpenBench.models import Profile


class RegistrationPolicyTests(TestCase):
    def test_manual_registration_blocks_direct_post(self):
        with patch.dict(OpenBench.views.OPENBENCH_CONFIG, {'require_manual_registration': True}):
            response = self.client.post('/register/', {
                'username': 'uninvited', 'email': 'test@example.com',
                'password1': 'example-password', 'password2': 'example-password',
            })
        self.assertRedirects(response, '/login/', fetch_redirect_response=False)
        self.assertFalse(User.objects.filter(username='uninvited').exists())
        self.assertFalse(Profile.objects.filter(user__username='uninvited').exists())

    def test_registration_still_works_when_enabled(self):
        with patch.dict(OpenBench.views.OPENBENCH_CONFIG, {'require_manual_registration': False}):
            response = self.client.post('/register/', {
                'username': 'invited', 'email': 'test@example.com',
                'password1': 'example-password', 'password2': 'example-password',
            })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Profile.objects.filter(user__username='invited').exists())
