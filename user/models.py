from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_migrate
from django.dispatch import receiver
from django.db.models.signals import post_save
from django.contrib.auth.models import AbstractUser

class Patient(models.Model): 
    ic_number = models.CharField(max_length=20, unique=True) 
    condition = models.CharField(max_length=255, blank=True)
    
    def __str__(self): return self.user.get_full_name()

class Doctor(models.Model):
    name = models.CharField(max_length=100)
    specialty = models.CharField(max_length=100)

    def __str__(self):
        return self.name


from django.db import models
from django.contrib.auth.models import User

class Appointment(models.Model):
    patient = models.ForeignKey(User, on_delete=models.CASCADE)
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE)
    date = models.DateField()
    time = models.TimeField()
    reason = models.TextField(blank=True)
    created_at= models.DateTimeField(auto_now_add=True)

    status = models.CharField(
        max_length=20,
        default="pending",
        choices=[
            ("pending", "Pending"),
            ("accepted", "Accepted"),
             ("rejected","Rejected"),
        ]
    )
    
    def __str__(self):
        return f"Appointment with {self.doctor.name} on {self.date} ({self.patient.username})"


def create_default_doctors(sender, **kwargs):
    from .models import Doctor
    if sender.name == 'user':  # make sure it runs only for your app
        default_doctors = [
            {'name': 'Dr. Aisha Rahman', 'specialty': 'Psychiatrist'},
            {'name': 'Dr. Daniel Lim', 'specialty': 'Clinical Psychologist'},
            {'name': 'Dr. Nurul Hana', 'specialty': 'Counselor'},
        ]
        for doc in default_doctors:
            Doctor.objects.get_or_create(name=doc['name'], specialty=doc['specialty'])
post_migrate.connect(create_default_doctors)
#sql injection testing
class TestPatient(models.Model):
    name = models.CharField(max_length=200)

    def __str__(self):
        return self.name

class Profile(models.Model): 
    user = models.OneToOneField(User, on_delete=models.CASCADE) 
    phone = models.TextField() 
    email = models.TextField() 
    ic = models.TextField() 
    address = models.TextField() 
    def __str__(self): return self.user.username



class AuditLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=255)
    description = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.action} - {self.timestamp}"
    

class TwoFactorAuth(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    secret_key = models.CharField(max_length=16)  # Base32 secret for TOTP
    is_enabled = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} 2FA"
    

