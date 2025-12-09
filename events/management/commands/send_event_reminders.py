from django.core.management.base import BaseCommand
from django.utils import timezone
from django.core.mail import send_mail
from datetime import timedelta

from events.models import EventRegistration


class Command(BaseCommand):
    help = "Send reminder emails to users 30 minutes before their registered events start."

    def handle(self, *args, **options):
        now = timezone.now()
        window_start = now
        window_end = now + timedelta(minutes=30)

        registrations = EventRegistration.objects.select_related("event", "user").filter(
            cancelled=False,
            reminder_sent=False,
            event__status="APPROVED",
            event__start_datetime__gte=window_start,
            event__start_datetime__lte=window_end,
        )

        count = 0
        for reg in registrations:
            user = reg.user
            event = reg.event
            if not user.email:
                continue

            send_mail(
                subject=f"[EMS] Reminder: {event.name} starts soon",
                message=(
                    f"Dear {user.username},\n\n"
                    f"This is a reminder that the event '{event.name}' will start at "
                    f"{event.start_datetime.strftime('%Y-%m-%d %H:%M')}.\n"
                    f"Venue: {event.venue}\n\n"
                    f"Thank you."
                ),
                from_email="no-reply@emsportal.com",
                recipient_list=[user.email],
                fail_silently=True,
            )

            reg.reminder_sent = True
            reg.save(update_fields=["reminder_sent"])
            count += 1

        self.stdout.write(self.style.SUCCESS(f"Sent {count} reminder email(s)."))
