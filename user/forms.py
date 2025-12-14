from django import forms
from .models import Appointment
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Profile
from django.core.validators import RegexValidator, EmailValidator
from django.conf import settings
from .encryption import encrypt_aes256, decrypt_aes256




class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['doctor','date', 'time', 'reason']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'time': forms.TimeInput(attrs={'type': 'time'}),
            'reason': forms.Textarea(attrs={'rows': 3}),
        }
import re
from django import forms
from django.contrib.auth.models import User
from .models import Profile
  # Make sure this import is correct

import re
from django import forms
from django.contrib.auth.models import User
from .models import Profile
from .encryption import encrypt_aes256

class RegisterForm(forms.ModelForm):
    first_name = forms.CharField(max_length=30, required=False)
    last_name = forms.CharField(max_length=30, required=False)
    ic = forms.CharField(max_length=20, required=True)
    phone = forms.CharField(max_length=20, required=True)
    email = forms.EmailField(required=True)
    address = forms.CharField(max_length=255, required=True)
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ['username']

    field_order = ['username','first_name','last_name','ic','phone','email','address','password','confirm_password']

    # --- VALIDATION ---

    def clean_first_name(self):
        name = self.cleaned_data.get("first_name")
        if name and not re.match(r"^[A-Za-z\s'-]+$", name):
            raise forms.ValidationError("First name can only contain letters.")
        return name

    def clean_last_name(self):
        name = self.cleaned_data.get("last_name")
        if name and not re.match(r"^[A-Za-z\s'-]+$", name):
            raise forms.ValidationError("Last name can only contain letters.")
        return name

    def clean_ic(self):
        ic = self.cleaned_data.get("ic")
        if not re.match(r"^\d{12}$", ic):
            raise forms.ValidationError("IC number must be 12 digits.")
        return ic

    def clean_phone(self):
        phone = self.cleaned_data.get("phone")
        if not re.match(r"^\d{9,11}$", phone):
            raise forms.ValidationError("Phone number must be 9–11 digits.")
        return phone

    def clean_address(self):
        address = self.cleaned_data.get("address", "")
        if "<" in address or ">" in address:
            raise forms.ValidationError("Address cannot contain HTML tags.")

        forbidden = ["--", ";", "'", '"', "/*", "*/", " OR ", " AND ", " DROP ", " SELECT ", " INSERT ", " DELETE ", " UPDATE "]
        for keyword in forbidden:
            if keyword.lower() in address.lower():
                raise forms.ValidationError("Invalid characters in address.")
        return address

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if not username.isalnum():
            raise forms.ValidationError("Username can only contain letters and numbers.")
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Username already exists.")
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Email already registered.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")
        if password != confirm_password:
            raise forms.ValidationError("Passwords do not match.")
        return cleaned_data

    # --- SAVE WITH ENCRYPTION ---

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        user.set_password(self.cleaned_data["password"])

        if commit:
            user.save()
            Profile.objects.create(
                user=user,
                phone=encrypt_aes256(self.cleaned_data['phone']),
                email=encrypt_aes256(self.cleaned_data['email']),
                ic=encrypt_aes256(self.cleaned_data['ic']),
                address=encrypt_aes256(self.cleaned_data['address']),
            )
        return user