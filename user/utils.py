# accounts/utils.py

from .models import AuditLog

# user/utils.py
from .models import AuditLog
from django.utils import timezone

def create_log(user, action, description, ip_address=None):
    """
    Create an audit log entry.
    :param user: User instance (or None for unauthenticated events)
    :param action: Short action description
    :param description: Detailed description of the action
    :param ip_address: Optional IP address string
    """
    AuditLog.objects.create(
        user=user,
        action=action,
        description=f"{description}" + (f" | IP: {ip_address}" if ip_address else ""),
        timestamp=timezone.now()
    )
