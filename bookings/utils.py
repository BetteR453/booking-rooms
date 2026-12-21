from django.core.mail import send_mail
from django.conf import settings
from notifications.models import Notification


def notify_booking(booking, subject, message):
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [booking.user.email], fail_silently=True)
    Notification.objects.create(user=booking.user, booking=booking, subject=subject, message=message)
