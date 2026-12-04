from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import Profile

class UserRegistrationForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=50,
        required=True,
        label='نام',
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'نام خود را وارد کنید'})
    )
    last_name = forms.CharField(
        max_length=50,
        required=True,
        label='نام خانوادگی',
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'نام خانوادگی را وارد کنید'})
    )
    email = forms.EmailField(
        required=True,
        label='ایمیل',
        widget=forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'example@mail.com'})
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-input',
            'placeholder': 'نام کاربری انگلیسی'
        })
        self.fields['password1'].widget.attrs.update({
            'class': 'form-input',
            'placeholder': 'رمز عبور حداقل ۸ کاراکتری'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-input',
            'placeholder': 'تکرار رمز عبور'
        })

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            user.profile.role_title = self.cleaned_data['role_title']
            user.profile.save()
        return user


class UserLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-input',
            'placeholder': 'نام کاربری خود را وارد کنید'
        })
        self.fields['password'].widget.attrs.update({
            'class': 'form-input',
            'placeholder': 'رمز عبور خود را وارد کنید'
        })



class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'نام'}),
            'last_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'نام خانوادگی'}),
            'email': forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'ایمیل'}),
        }


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['role_title', 'avatar', 'bio']
        widgets = {
            'role_title': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'مثلاً: Team Lead یا Backend Developer'}),
            'avatar': forms.FileInput(attrs={'class': 'form-input', 'accept': 'image/png,image/jpeg'}),
            'bio': forms.Textarea(attrs={'class': 'form-input', 'rows': 3, 'placeholder': 'معرفی کوتاه، مهارت‌ها و تخصص‌های شما...'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if not (user and (user.is_superuser or user.is_staff)):
            self.fields.pop('role_title', None)