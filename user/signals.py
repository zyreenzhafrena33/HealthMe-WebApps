# user/signals.py
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver
from user.utils import create_log

@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    ip = get_client_ip(request)
    create_log(user, "Login", f"{user.username} logged in successfully", ip_address=ip)

@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    ip = get_client_ip(request)
    create_log(user, "Logout", f"{user.username} logged out", ip_address=ip)

@receiver(user_login_failed)
def log_failed_login(sender, credentials, request, **kwargs):
    username = credentials.get('username', 'Unknown')
    ip = get_client_ip(request)
    create_log(None, "Failed Login", f"Failed login attempt for username: {username}", ip_address=ip)


def get_client_ip(request):
    """Helper function to get the client IP from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip
