import sys
from pathlib import Path

BASE = Path.cwd()
if not (BASE / 'manage.py').exists():
    print('ERROR: run from examfolder')
    sys.exit(1)

FILES = {

'accounts/models.py': '''\
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ('employee', 'Сотрудник'),
        ('manager', 'Менеджер'),
        ('admin', 'Администратор'),
    ]
    role = models.CharField('Роль', max_length=20, choices=ROLE_CHOICES, default='employee')

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def is_manager_or_admin(self):
        return self.role in ('manager', 'admin') or self.is_superuser

    def is_admin_role(self):
        return self.role == 'admin' or self.is_superuser
''',

'accounts/admin.py': '''\
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_staff')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    fieldsets = UserAdmin.fieldsets + (('Роль', {'fields': ('role',)}),)
''',

'rooms/admin.py': '''\
from django.contrib import admin
from .models import Room


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'capacity', 'floor', 'equipment')
    list_filter = ('floor', 'capacity')
    search_fields = ('name', 'equipment', 'description')
''',

'bookings/admin.py': '''\
from django.contrib import admin
from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('room', 'date', 'start_time', 'end_time', 'topic', 'user', 'participants', 'status')
    list_filter = ('status', 'date', 'room', 'recurring_weekly')
    search_fields = ('topic', 'host', 'description', 'user__username')
''',

'notifications/admin.py': '''\
from django.contrib import admin
from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('subject', 'user', 'booking', 'created_at', 'sent_at')
    list_filter = ('created_at',)
    search_fields = ('subject', 'message', 'user__username')
''',

'bookings/views.py': '''\
from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from .models import Booking
from .forms import BookingForm
from .utils import notify_booking
from rooms.models import Room


@login_required
def booking_create(request):
    initial = {}
    if 'room' in request.GET:
        initial['room'] = request.GET['room']
    form = BookingForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        booking = form.save(commit=False)
        booking.user = request.user
        booking.save()
        notify_booking(
            booking,
            'Бронирование создано',
            f'Вы забронировали {booking.room.name} на {booking.date} {booking.start_time}-{booking.end_time}.\\n'
            f'Тема: {booking.topic}\\nОрганизатор: {booking.host or "не указан"}\\n'
            f'Участников: {booking.participants}'
        )
        if booking.recurring_weekly:
            for i in range(1, 5):
                new_date = booking.date + timedelta(weeks=i)
                child = Booking(
                    room=booking.room, user=booking.user, date=new_date,
                    start_time=booking.start_time, end_time=booking.end_time,
                    topic=booking.topic, host=booking.host, description=booking.description,
                    participants=booking.participants,
                    recurring_weekly=False, parent=booking,
                )
                try:
                    child.save()
                except Exception:
                    pass
        messages.success(request, 'Бронь создана')
        return redirect('my_bookings')
    return render(request, 'bookings/booking_form.html', {'form': form})


@login_required
def booking_edit(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if booking.user != request.user and not request.user.is_admin_role():
        messages.error(request, 'Редактировать бронь может только её автор или администратор')
        return redirect('my_bookings')
    form = BookingForm(request.POST or None, instance=booking)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Бронь обновлена')
        return redirect('my_bookings')
    return render(request, 'bookings/booking_form.html', {'form': form})


@login_required
def booking_cancel(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if booking.user != request.user and not request.user.is_admin_role():
        messages.error(request, 'Отменить бронь может только её автор или администратор')
        return redirect('my_bookings')
    if request.method == 'POST':
        booking.status = 'cancelled'
        booking.save()
        notify_booking(booking, 'Бронирование отменено', f'Бронь {booking.room.name} на {booking.date} отменена.')
        return redirect('my_bookings')
    return render(request, 'bookings/booking_confirm_cancel.html', {'booking': booking})


@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(user=request.user).select_related('room')
    return render(request, 'bookings/my_bookings.html', {'bookings': bookings})


@login_required
def calendar_view(request):
    rooms = Room.objects.all()
    return render(request, 'bookings/calendar.html', {'rooms': rooms})


@login_required
def calendar_events(request):
    room_id = request.GET.get('room')
    start = request.GET.get('start')
    end = request.GET.get('end')
    qs = Booking.objects.filter(status='active').select_related('room', 'user')
    if room_id:
        qs = qs.filter(room_id=room_id)
    if start:
        qs = qs.filter(date__gte=start[:10])
    if end:
        qs = qs.filter(date__lte=end[:10])
    events = []
    for b in qs:
        events.append({
            'id': b.id,
            'title': f'{b.room.name}: {b.topic}',
            'start': f'{b.date}T{b.start_time}',
            'end': f'{b.date}T{b.end_time}',
            'backgroundColor': '#2563eb' if b.user_id == request.user.id else '#64748b',
            'borderColor': 'transparent',
            'textColor': '#ffffff',
            'url': f'/bookings/{b.id}/edit/',
            'extendedProps': {
                'host': b.host or 'не указан',
                'description': b.description or '—',
                'participants': b.participants,
                'author': b.user.username,
            },
        })
    return JsonResponse(events, safe=False)
''',

'api/views.py': '''\
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from rooms.models import Room
from bookings.models import Booking


def rooms_api(request):
    data = [
        {'id': r.id, 'name': r.name, 'capacity': r.capacity,
         'equipment': r.equipment, 'floor': r.floor, 'description': r.description}
        for r in Room.objects.all()
    ]
    return JsonResponse(data, safe=False)


@csrf_exempt
def bookings_api(request):
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return JsonResponse({'error': 'Authentication required'}, status=401)
        try:
            payload = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        required = ['room', 'date', 'start_time', 'end_time', 'topic', 'participants']
        if not all(k in payload for k in required):
            return JsonResponse({'error': 'Missing fields'}, status=400)
        try:
            booking = Booking(
                room_id=payload['room'],
                user=request.user,
                date=payload['date'],
                start_time=payload['start_time'],
                end_time=payload['end_time'],
                topic=payload['topic'],
                host=payload.get('host', ''),
                description=payload.get('description', ''),
                participants=payload['participants'],
            )
            booking.save()
            return JsonResponse({'id': booking.id, 'status': 'created'}, status=201)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    if request.method != 'GET':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    date = request.GET.get('date')
    qs = Booking.objects.filter(status='active').select_related('room', 'user')
    if date:
        qs = qs.filter(date=date)
    data = [
        {
            'id': b.id, 'room': b.room.name, 'date': str(b.date),
            'start_time': str(b.start_time), 'end_time': str(b.end_time),
            'topic': b.topic, 'host': b.host, 'participants': b.participants,
            'user': b.user.username,
        }
        for b in qs
    ]
    return JsonResponse(data, safe=False)
''',

'api/urls.py': '''\
from django.urls import path
from . import views

urlpatterns = [
    path('rooms/', views.rooms_api, name='api_rooms'),
    path('bookings/', views.bookings_api, name='api_bookings'),
]
''',
}

# Append red errorlist styling to base.html if not already present
base = BASE / 'templates/base.html'
txt = base.read_text(encoding='utf-8')
if '.errorlist' not in txt:
    txt = txt.replace('</style>', '''        .errorlist {
            list-style: none;
            padding: .75rem 1rem;
            margin: .5rem 0 1rem;
            background: #fee2e2;
            color: #991b1b;
            border-radius: .85rem;
            font-weight: 500;
        }
    </style>''')
    base.write_text(txt, encoding='utf-8')
    print('  updated templates/base.html (errorlist style)')

for path, content in FILES.items():
    p = BASE / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8')
    print(f'  updated {path}')

print(f'\nOK: {len(FILES)} files finalized.')