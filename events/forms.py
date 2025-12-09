from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Event, EventFeedback, UserProfile, EventMaterial

class EventCreateForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = [
            'name', 'event_type', 'organizing_department',
            'description', 'start_datetime', 'end_datetime',
            'venue', 'coordinators', 'participant_group',
            'registration_required', 'max_participants', 'resources',
        ]
        widgets = {
            'start_datetime': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'end_datetime': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'resources': forms.CheckboxSelectMultiple(),
            'coordinators': forms.SelectMultiple(
                attrs={'class': 'form-select form-select-sm', 'style': 'max-width: 140px;'}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['coordinators'].queryset = User.objects.filter(
            profile__role='TEACHER'
        )


class TeacherEventProposalForm(EventCreateForm):
    class Meta(EventCreateForm.Meta):
        fields = [
            'name', 'event_type', 'organizing_department',
            'description', 'start_datetime', 'end_datetime',
            'coordinators', 'participant_group',
            'registration_required', 'max_participants',
        ]


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = EventFeedback
        fields = ['rating', 'comments']


class UserRegistrationForm(UserCreationForm):
    role = forms.ChoiceField(choices=UserProfile.ROLE_CHOICES)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data.get('email')
        if commit:
            user.save()
        return user


class EventMaterialForm(forms.ModelForm):
    class Meta:
        model = EventMaterial
        fields = ['file']


class AdminRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data.get('email')
        user.is_staff = True
        user.is_superuser = True
        if commit:
            user.save()
        return user
