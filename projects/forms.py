from django import forms
from .models import Project


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ['title', 'description', 'status', 'deadline', 'members']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'عنوان پروژه را وارد کنید...'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-input',
                'rows': 3,
                'placeholder': 'توضیحات و اهداف پروژه...'
            }),
            'status': forms.Select(attrs={'class': 'form-input'}),
            'deadline': forms.DateInput(attrs={
                'class': 'form-input',
                'type': 'date'
            }),
            'members': forms.SelectMultiple(attrs={
                'class': 'form-input',
                'style': 'height: 110px;'
            }),
        }