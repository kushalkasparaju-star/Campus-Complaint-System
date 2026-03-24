from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

User = get_user_model()


class RegistrationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "college_id", "department", "role", "password1", "password2"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        required_domain = settings.COLLEGE_EMAIL_DOMAIN.lower()
        if not email.endswith(f"@{required_domain}"):
            raise forms.ValidationError(f"Use your college email (@{required_domain}).")
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        email = self.cleaned_data["email"].lower()
        user.email = email
        user.username = email
        if commit:
            user.save()
        return user


class EmailLoginForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "college_id", "department"]
