from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from rooms.models import Room


class Booking(models.Model):
    STATUS_CHOICES = [
        ('active', 'Активна'),
        ('cancelled', 'Отменена'),
    ]

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='bookings', verbose_name='Переговорная комната')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings', verbose_name='Автор брони')
    date = models.DateField('Дата')
    start_time = models.TimeField('Время начала')
    end_time = models.TimeField('Время окончания')
    topic = models.CharField('Тема мероприятия', max_length=200)
    host = models.CharField(
        'Организатор / Хост',
        max_length=150,
        blank=True,
        help_text='ФИО, должность или подразделение (например: учебный отдел, декан, сотрудник)',
    )
    description = models.TextField(
        'Описание мероприятия',
        blank=True,
        help_text='Повестка, подробности, требования к оборудованию',
    )
    participants = models.PositiveIntegerField('Количество участников')
    recurring_weekly = models.BooleanField('Повторять еженедельно (4 недели)', default=False)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='children')
    status = models.CharField('Статус', max_length=10, choices=STATUS_CHOICES, default='active')
    reminder_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Бронирование'
        verbose_name_plural = 'Бронирования'
        ordering = ['date', 'start_time']

    def clean(self):
        if self.start_time >= self.end_time:
            raise ValidationError('Время начала должно быть раньше времени окончания')
        if self.room_id and self.participants > self.room.capacity:
            raise ValidationError('Количество участников превышает вместимость комнаты')
        if self.room_id and self.date and self.start_time and self.end_time:
            qs = Booking.objects.filter(
                room=self.room,
                date=self.date,
                status='active',
                start_time__lt=self.end_time,
                end_time__gt=self.start_time,
            ).exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError('Это время уже занято другой бронью')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.room.name} {self.date} {self.start_time}-{self.end_time}'
