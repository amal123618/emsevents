from django.utils import timezone

from .models import NotificationLog


def notification_count(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {}

    count = NotificationLog.objects.filter(
        recipient=user,
        is_read=False,
    ).count()
    return {"notification_count": count}
