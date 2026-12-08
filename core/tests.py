import shutil
import tempfile
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .forms import ProfileForm, SignupForm
from .models import Profile


class AvatarUploadTests(TestCase):
    def setUp(self):
        self.media_root = tempfile.mkdtemp()
        self.settings_override = override_settings(MEDIA_ROOT=self.media_root)
        self.settings_override.enable()

    def tearDown(self):
        self.settings_override.disable()
        shutil.rmtree(self.media_root)

    @staticmethod
    def avatar_file():
        image = BytesIO()
        Image.new('RGB', (16, 16), 'blue').save(image, format='PNG')
        return SimpleUploadedFile(
            'avatar.png', image.getvalue(), content_type='image/png',
        )

    def test_avatar_is_uploaded_during_signup(self):
        response = self.client.post(reverse('core:signup'), {
            'username': 'new-user',
            'email': 'new@example.com',
            'first_name': 'Анна',
            'avatar': self.avatar_file(),
            'password1': 'safe-password-123',
            'password2': 'safe-password-123',
        })

        profile = Profile.objects.get(user__username='new-user')
        self.assertRedirects(response, reverse('questions:index'))
        self.assertTrue(profile.avatar.name.startswith('avatars/'))
        self.assertNotEqual(profile.avatar.name, 'avatars/avatar.png')
        self.assertTrue(profile.avatar.storage.exists(profile.avatar.name))

    def test_avatar_can_be_changed_in_profile(self):
        user = User.objects.create_user('user', password='password')
        Profile.objects.create(user=user)
        self.client.force_login(user)

        response = self.client.post(reverse('core:profile'), {
            'username': 'user',
            'email': 'user@example.com',
            'avatar': self.avatar_file(),
        })

        user.profile.refresh_from_db()
        self.assertRedirects(response, reverse('core:profile'))
        self.assertTrue(user.profile.avatar.name.startswith('avatars/'))

    def test_avatar_extension_is_validated(self):
        user = User.objects.create_user('user', password='password')
        form = ProfileForm(
            data={'username': 'user', 'email': 'user@example.com'},
            files={'avatar': SimpleUploadedFile(
                'avatar.gif',
                self.avatar_file().read(),
                content_type='image/png',
            )},
            instance=user,
        )

        self.assertFalse(form.is_valid())
        self.assertIn('avatar', form.errors)

    def test_avatar_size_is_validated(self):
        user = User.objects.create_user('user', password='password')
        oversized_image = self.avatar_file().read() + b'0' * (5 * 1024 * 1024)
        form = ProfileForm(
            data={'username': 'user', 'email': 'user@example.com'},
            files={'avatar': SimpleUploadedFile(
                'avatar.png', oversized_image, content_type='image/png',
            )},
            instance=user,
        )

        self.assertFalse(form.is_valid())
        self.assertIn('avatar', form.errors)

    def test_signup_rolls_back_user_if_profile_creation_fails(self):
        form = SignupForm(data={
            'username': 'atomic-user',
            'email': 'atomic@example.com',
            'first_name': 'Анна',
            'password1': 'safe-password-123',
            'password2': 'safe-password-123',
        })
        self.assertTrue(form.is_valid())

        with patch(
            'core.forms.Profile.objects.create',
            side_effect=RuntimeError('profile creation failed'),
        ), self.assertRaises(RuntimeError):
            form.save()

        self.assertFalse(User.objects.filter(username='atomic-user').exists())
