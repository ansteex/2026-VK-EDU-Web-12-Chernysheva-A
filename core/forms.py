from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Profile


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs['class'] = 'form-control'
        self.fields['password'].widget.attrs['class'] = 'form-control'


class SignupForm(UserCreationForm):
    email = forms.EmailField(label='Email', required=True)
    first_name = forms.CharField(label='Имя', max_length=150)
    avatar = forms.ImageField(label='Аватар', required=False)

    class Meta:
        model = User
        fields = (
            'username', 'email', 'first_name', 'avatar', 'password1', 'password2',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'

    def save(self, commit=True):
        user = super().save(commit)
        if commit:
            Profile.objects.create(
                user=user,
                avatar=self.cleaned_data.get('avatar'),
            )
        return user


class ProfileForm(forms.ModelForm):
    email = forms.EmailField(label='Email', required=True)
    avatar = forms.ImageField(label='Аватар', required=False)

    class Meta:
        model = User
        fields = ('username', 'email', 'avatar')
        labels = {
            'username': 'Имя пользователя',
            'email': 'Email',
            'avatar': 'Аватар',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'

    def save(self, commit=True):
        user = super().save(commit)
        if commit:
            profile, _ = Profile.objects.get_or_create(user=user)
            avatar = self.cleaned_data.get('avatar')
            if avatar:
                profile.avatar = avatar
                profile.save(update_fields=['avatar'])
        return user
