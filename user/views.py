from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.contrib.auth.models import User
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.utils import timezone
from .models import Doctor, Appointment, Profile
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Q
from datetime import datetime, time, timedelta
from django.utils import timezone
from .forms import RegisterForm
from .encryption import decrypt_aes256
from cryptography.fernet import InvalidToken
from django.contrib.auth import login
from user.utils import create_log
import pyotp
import qrcode
from io import BytesIO
import base64
from django.shortcuts import render, redirect
from .models import TwoFactorAuth
from django.contrib.auth import authenticate, login as auth_login
import io
from django.contrib.auth import logout as auth_logout
from .models import Patient

def home(request):
    return render(request, 'home.html')



from django.shortcuts import render, redirect
from django.contrib.auth import authenticate
from django.contrib import messages
from .models import TwoFactorAuth, User

from django.contrib.auth import authenticate, login
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import TwoFactorAuth
from .models import Patient, Doctor, Appointment, Profile

from django.contrib.auth.models import Group

from django.contrib.auth import authenticate, login
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.models import Group
from .models import TwoFactorAuth


from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from .models import TwoFactorAuth

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib import messages
from .models import TwoFactorAuth, Doctor, Patient


def login_view(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user:
            # Step 1: Admin goes straight to admin dashboard
            if user.is_superuser:
                login(request, user)  # log in immediately
                return redirect('admin_dashboard')  # your existing admin dashboard URL name

            # Step 2: Store user ID for 2FA
            request.session['pre_2fa_user_id'] = user.id

            # Step 3: Reset 2FA for doctor/patient
            tfa, created = TwoFactorAuth.objects.get_or_create(user=user)
            tfa.is_enabled = False
            tfa.secret_key = ''  # will be generated in setup_2fa
            tfa.save()

            # Step 4: Redirect to 2FA setup
            return redirect('setup_2fa')

        else:
            messages.error(request, "Invalid username or password.")

    return render(request, "registration/login.html")


       
@login_required
def logout_view(request):
    user = request.user
    # Reset 2FA secret so next login generates a new QR
    try:
        tfa = TwoFactorAuth.objects.get(user=user)
        tfa.is_enabled = False
        tfa.secret_key = ''
        tfa.save()
    except TwoFactorAuth.DoesNotExist:
        pass

    auth_logout(request)
    return redirect('login')

# this is for registration
def registration_view(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Registration successful! You can now log in.")
            return redirect('login')
        else:
            # form errors will automatically show in the template
            return render(request, 'registration/register.html', {'form': form})
    else:
        form = RegisterForm()

    if form.is_valid():
        user = form.save()
        create_log(user, "Registration", f"User {user.username} registered.")

    return render(request, 'registration/register.html', {'form': form})


# below is for admin fx
def admin_dashboard(request):
    return render(request, 'admin_dashbaord.html')

@login_required

@user_passes_test(lambda u: u.is_staff or u.is_superuser)
def admin_dashboard(request):
    return render(request, 'admin_dashboard.html')

def is_admin(user):
    return user.is_staff

@login_required
def admin_dashboard(request):
    today = timezone.now().date()
    week_start = today - timedelta(days=today.weekday())  # Monday
    week_end = week_start + timedelta(days=6)

    # Query counts
    today_appointments = Appointment.objects.filter(date=today).count()
    week_appointments = Appointment.objects.filter(date__range=[week_start, week_end]).count()
    upcoming_appointments = Appointment.objects.filter(date__gt=today).count()

    # List of today's appointments
    appointments_today = Appointment.objects.filter(date=today).order_by('time')

    context = {
        'today_appointments': today_appointments,
        'week_appointments': week_appointments,
        'upcoming_appointments': upcoming_appointments,
        'appointments_today': appointments_today,
    }
# data passed to the adminpage
    return render(request, 'admin_dashboard.html', context)

from django.db import connection
from django.db.models import Q
from datetime import datetime

def view_appointments(request):
    query = request.GET.get('search')
    appointments = Appointment.objects.all()

    if query:
        filters = Q(patient__username__icontains=query) | \
                  Q(doctor__name__icontains=query) | \
                  Q(reason__icontains=query) | \
                  Q(status__icontains=query)

        # Try parse date
        try:
            parsed_date = datetime.strptime(query, "%Y-%m-%d").date()
            filters |= Q(date=parsed_date)
        except ValueError:
            pass

        # Try parse time
        try:
            parsed_time = datetime.strptime(query, "%H:%M").time()
            filters |= Q(time=parsed_time)
        except ValueError:
            pass

        appointments = appointments.filter(filters)

    return render(request, 'view_appointments.html', {'appointments': appointments})

from django.shortcuts import get_object_or_404, redirect

def approve_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id)
    appointment.status = "accepted"
    appointment.save()
    create_log(request.user, "Admin Action", f"Admin {request.user.username} approved appointment {appointment.id}.")
    return redirect('view_appointments')  # back to admin dashboard

def reject_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id)
    appointment.status = "rejected"
    appointment.reschedule_requested = True  # optional
    appointment.save()
    create_log(request.user, "Admin Action", f"Admin {request.user.username} rejected appointment {appointment.id}.")
    return redirect('view_appointments')

from django.shortcuts import get_object_or_404, redirect, render
from .forms import AppointmentForm

def reschedule_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id, patient=request.user)

    if request.method == "POST":
        # Update the existing appointment
        appointment.doctor_id = request.POST.get('doctor')
        appointment.date = request.POST.get('date')
        appointment.time = request.POST.get('time')
        appointment.reason = request.POST.get('reason')
        appointment.status = "pending"  # reset status
        appointment.save()
        return redirect('patient_dashboard')
    
    # Prefill the form values in the template context
    doctors = Doctor.objects.all()
    return render(request, 'book_appointment.html', {
        'doctors': doctors,
        'appointment': appointment,
        'reschedule': True  # flag to indicate reschedule
    })
  
def all_appointments(request):
    appointments = Appointment.objects.all().order_by('-date', 'time')
    return render(request, 'view_appointments.html', {'appointments': appointments})

def edit_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id)
    doctors = Doctor.objects.all()

    if request.method == 'POST':
        doctor_id = request.POST['doctor']
        appointment.doctor = Doctor.objects.get(id=doctor_id)
        appointment.date = request.POST['date']
        appointment.time = request.POST['time']
        appointment.reason = request.POST['reason']
        appointment.save()
        messages.success(request, "Appointment updated successfully!")
        return redirect('view_appointments')

    return render(request, 'edit_appointment.html', {'appointment': appointment, 'doctors': doctors})

def delete_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id)

    # Log BEFORE deletion
    create_log(
        request.user,
        "Delete Appointment",
        f"Admin {request.user.username} deleted appointment ID {appointment.id} "
        f"for patient {appointment.patient.username}."
    )

    appointment.delete()

    messages.success(request, "Appointment deleted.")
    return redirect('view_appointments')

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from user.models import Patient, Appointment
# below is for patient 

from user.models import Patient, Appointment

@login_required
@login_required
@login_required
@login_required
def patient_dashboard(request):
    user = request.user
    profile = getattr(user, 'profile', None)  # safe get profile

    doctors = Doctor.objects.all()

    # Fetch all appointments for this logged-in user
    appointments = Appointment.objects.filter(patient=user).order_by('-date', 'time')

    return render(request, 'patient_dashboard.html', {
        'user': user,
        'profile': profile,
        'doctors': doctors,
        'appointments': appointments,
    })




@login_required
@login_required
def book_appointment(request, appointment_id=None):
    appointment = None
    reschedule = False

   
    if appointment_id:
        # Fetch appointment for this patient only
        appointment = get_object_or_404(Appointment, id=appointment_id, patient=patient)
        reschedule = True

    if request.method == "POST":
        doctor_id = request.POST.get('doctor')
        date = request.POST.get('date')
        time_slot = request.POST.get('time')
        reason = request.POST.get('reason')

        # Check if doctor already has a booking at this time
        conflict = Appointment.objects.filter(
            doctor_id=doctor_id,
            date=date,
            time=time_slot
        )
        if appointment:  # exclude current appointment if rescheduling
            conflict = conflict.exclude(id=appointment.id)

        if conflict.exists():
            messages.error(request, "This time slot is already booked for this doctor. Please choose another.")
        else:
            doctor = Doctor.objects.get(id=doctor_id)
            
            if appointment:  # reschedule
                old_date = appointment.date
                old_time = appointment.time

                appointment.doctor = doctor
                appointment.date = date
                appointment.time = time_slot
                appointment.reason = reason
                appointment.status = "pending"
                appointment.save()

                # Log the reschedule
                create_log(
                    request.user,
                    "Patient Action",
                    f"{request.user.username} rescheduled appointment ID {appointment.id} "
                    f"from {old_date} {old_time} to {appointment.date} {appointment.time} with Dr. {doctor.name}."
                )
            else:  # new appointment
                new_appointment = Appointment.objects.create(
                    patient=request.user,
                    doctor=doctor,
                    date=date,
                    time=time_slot,
                    reason=reason,
                    status="pending"
                )

                # Log the booking
                create_log(
                    request.user,
                    "Patient Action",
                    f"{request.user.username} booked an appointment (ID {new_appointment.id}) "
                    f"with Dr. {doctor.name} on {date} at {time_slot}."
                )

            return redirect('patient_dashboard')

    # Generate 30-min time slots
    from datetime import datetime, timedelta
    start_time = datetime.strptime("10:00", "%H:%M").time()
    end_time = datetime.strptime("17:00", "%H:%M").time()
    slot_interval = timedelta(minutes=30)
    slots = []
    current = datetime.combine(datetime.today(), start_time)
    end_datetime = datetime.combine(datetime.today(), end_time)
    while current <= end_datetime:
        slots.append(current.time().strftime("%H:%M"))
        current += slot_interval

    # Remove already booked slots for selected doctor and date
    selected_date = request.GET.get('date') or (appointment.date if appointment else None)
    selected_doctor = request.GET.get('doctor') or (appointment.doctor.id if appointment else None)

    if selected_date and selected_doctor:
        booked = Appointment.objects.filter(
            doctor_id=selected_doctor,
            date=selected_date
        )
        if appointment:
            booked = booked.exclude(id=appointment.id)
        booked_times = [a.time.strftime("%H:%M") for a in booked]
        slots = [s for s in slots if s not in booked_times]

    # Pass all doctors to template for dropdown
    doctors = Doctor.objects.all()

    return render(request, 'book_appointment.html', {
        'doctors': doctors,
        'appointment': appointment,
        'reschedule': reschedule,
        'slots': slots,
        'selected_date': selected_date,
        'selected_doctor': selected_doctor
    })



def setup_2fa(request):
    user_id = request.session.get('pre_2fa_user_id')
    if not user_id:
        return redirect('login')

    user = User.objects.get(id=user_id)
    tfa, created = TwoFactorAuth.objects.get_or_create(user=user)
    tfa.secret_key = pyotp.random_base32()
    tfa.is_enabled = False
    tfa.save()

    totp = pyotp.TOTP(tfa.secret_key)
    uri = totp.provisioning_uri(name=user.username, issuer_name="HealthMe")

    # QR generation
    img = qrcode.make(uri)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    qr_image = base64.b64encode(buffer.getvalue()).decode()

    if request.method == "POST":
        token = request.POST.get('token')
        if totp.verify(token):
            tfa.is_enabled = True
            tfa.save()
            auth_login(request, user)
            ip = get_client_ip(request)
            create_log(user, "2FA Setup", f"{user.username} set up 2FA", ip_address=ip)


            # Role-based redirect
            if user.is_superuser:
                return redirect('admin_dashboard')
            elif hasattr(user, 'doctor'):
                return redirect('doctor_dashboard')
            elif hasattr(user, 'patient'):
                return redirect('patient_dashboard')
            else:
                return redirect('login')  # fallback
        else:
            messages.error(request, "Invalid 2FA code.")

    return render(request, "setup_2fa.html", {"qr_image": qr_image})


def verify_2fa(request):
    user_id = request.session.get('pre_2fa_user_id')
    if not user_id:
        return redirect('login')

    user = User.objects.get(id=user_id)
    tfa = TwoFactorAuth.objects.get(user=user)

    if request.method == "POST":
        token = request.POST.get('token')
        totp = pyotp.TOTP(tfa.secret_key)

        if totp.verify(token):
            # Mark 2FA as enabled
            tfa.is_enabled = True
            tfa.save()

            # Log user in
            auth_login(request, user)
           
            # Redirect based on role
            if user.is_superuser:
                return redirect('admin_dashboard')
            else:
                return redirect('patient_dashboard')
        else:
            messages.error(request, "Invalid 2FA code. Try again.")
          

    return render(request, "verify_2fa.html")


from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from user.utils import create_log

@receiver(user_logged_in)
def log_user_login(sender, user, request, **kwargs):
    create_log(user, "Login", "User logged in.")

from django.contrib.auth.signals import user_logged_out

@receiver(user_logged_out)
def log_user_logout(sender, user, request, **kwargs):
    create_log(user, "Logout", "User logged out.")
# accounts/views.py
from .models import AuditLog

def view_logs(request):
    logs = AuditLog.objects.all().order_by('-timestamp')
    return render(request, "accounts/logs.html", {"logs": logs})

def add_log(user, action, description):
    from user.models import ActivityLog  # import inside function

    ActivityLog.objects.create(
        user=user,
        action=action,
        description=description
    )