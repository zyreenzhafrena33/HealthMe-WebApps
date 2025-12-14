from django.urls import path, include
from .views import home,registration_view, login_view, logout_view
from . import views
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

urlpatterns = [
    path('', home, name='home'),
    path('register/', registration_view, name='register'),
    path('login/', login_view, name="login"),
    path('logout/', logout_view, name="logout" ),
    path('patient/dashboard/', views.patient_dashboard, name='patient_dashboard'),
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('book/', views.book_appointment, name='book_appointment'),
    path('appointments/edit/<int:appointment_id>/', views.edit_appointment, name='edit_appointment'),
    path('appointments/delete/<int:appointment_id>/', views.delete_appointment, name='delete_appointment'),
    path('appointments/', views.view_appointments, name='view_appointments'),
    path('appointments/approve/<int:appointment_id>/', views.approve_appointment, name='approve_appointment'),
    path('appointments/reject/<int:appointment_id>/', views.reject_appointment, name='reject_appointment'),
    path('appointments/reschedule/<int:appointment_id>/', views.book_appointment, name='reschedule_appointment'),
    path('login/', views.login_view, name='login'),
    path('verify-2fa/', views.verify_2fa, name='verify_2fa'),
    path('setup-2fa/', views.setup_2fa, name='setup_2fa'),
   
]
