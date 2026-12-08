from pathlib import Path
from uuid import uuid4

from django.contrib.auth.models import User
from django.db import models
from django.templatetags.static import static


def avatar_upload_to(instance, filename):
    extension = Path(filename).suffix.lower()
    return f'avatars/{uuid4().hex}{extension}'


class Profile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile',
        verbose_name='пользователь',
    )
    avatar = models.ImageField(
        'аватар',
        upload_to=avatar_upload_to,
        blank=True,
    )

    @property
    def avatar_url(self):
        """Return an uploaded avatar or the bundled default image."""
        if self.avatar and self.avatar.storage.exists(self.avatar.name):
            return self.avatar.url
        return static('img/avatar.png')

    class Meta:
        verbose_name = 'профиль'
        verbose_name_plural = 'профили'

    def __str__(self):
        return self.user.username
