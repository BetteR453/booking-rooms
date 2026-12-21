from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from bookings.models import Booking
from notifications.models import Notification


class Command(BaseCommand):
    help = 'Отправляет напоминания за 15 минут до начала брони'

    def handle(self, *args, **options):
        now = timezone.localtime()
        target = now + timedelta(minutes=15)
        sent = 0
        for b in Booking.objects.filter(status='active', reminder_sent=False).select_related('user', 'room'):
            start = timezone.make_aware(datetime.combine(b.date, b.start_time))
            if now <= start <= target:
                send_mail(
                    'Напоминание о брони',
                    f'Напоминаем: {b.room.name} в {b.start_time} ({b.topic}).',
                    settings.DEFAULT_FROM_EMAIL,
                    [b.user.email],
                    fail_silently=True,
                )
                Notification.objects.create(user=b.user, booking=b, subject='Напоминание', message='За 15 минут до начала')
                b.reminder_sent = True
                b.save(update_fields=['reminder_sent'])
                sent += 1
        self.stdout.write(f'Отправлено напоминаний: {sent}')
