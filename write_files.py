import sys
from pathlib import Path

BASE = Path.cwd()
if not (BASE / 'manage.py').exists():
    print('ERROR: run this from examfolder (where manage.py is).')
    sys.exit(1)

FILES = {

# ---------------- config/settings.py ----------------
'config/settings.py': '''\
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-exam-placeholder-key-not-for-production'
DEBUG = True
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'accounts',
    'rooms',
    'bookings',
    'notifications',
    'api',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_USER_MODEL = 'accounts.User'

LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'Europe/Moscow'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'room_list'
LOGOUT_REDIRECT_URL = 'login'

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = 'noreply@exam.local'
''',

# ---------------- config/urls.py ----------------
'config/urls.py': '''\
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('rooms/', include('rooms.urls')),
    path('bookings/', include('bookings.urls')),
    path('api/', include('api.urls')),
    path('', include('rooms.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
''',

# ---------------- accounts ----------------
'accounts/models.py': '''\
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ('employee', 'Сотрудник'),
        ('manager', 'Менеджер'),
        ('admin', 'Администратор'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='employee')

    def is_manager_or_admin(self):
        return self.role in ('manager', 'admin') or self.is_superuser
''',

'accounts/forms.py': '''\
from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remove Django 5.1+ "usable_password" checkbox for a cleaner form
        self.fields.pop('usable_password', None)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')
''',

'accounts/views.py': '''\
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from .forms import RegisterForm
from bookings.models import Booking


def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('room_list')
    else:
        form = RegisterForm()
    return render(request, 'accounts/register.html', {'form': form})


@login_required
def profile(request):
    bookings = Booking.objects.filter(user=request.user).select_related('room').order_by('-date', '-start_time')
    return render(request, 'accounts/profile.html', {'bookings': bookings})
''',

'accounts/urls.py': '''\
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='accounts/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('profile/', views.profile, name='profile'),
]
''',

'accounts/admin.py': '''\
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

admin.site.register(User, UserAdmin)
''',

# ---------------- rooms ----------------
'rooms/models.py': '''\
from django.db import models


class Room(models.Model):
    name = models.CharField(max_length=100)
    capacity = models.PositiveIntegerField()
    equipment = models.CharField(max_length=255, blank=True, help_text='Например: проектор, доска')
    floor = models.IntegerField()
    photo = models.ImageField(upload_to='rooms/', blank=True, null=True)

    def __str__(self):
        return f'{self.name} (эт. {self.floor}, до {self.capacity} чел.)'

    class Meta:
        ordering = ['name']
''',

'rooms/forms.py': '''\
from django import forms
from .models import Room


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ['name', 'capacity', 'equipment', 'floor', 'photo']
''',

'rooms/views.py': '''\
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from .models import Room
from .forms import RoomForm


def room_list(request):
    rooms = Room.objects.all()
    capacity = request.GET.get('capacity', '').strip()
    equipment = request.GET.get('equipment', '').strip()
    floor = request.GET.get('floor', '').strip()
    if capacity:
        try:
            rooms = rooms.filter(capacity__gte=int(capacity))
        except ValueError:
            pass
    if equipment:
        rooms = rooms.filter(equipment__icontains=equipment)
    if floor:
        try:
            rooms = rooms.filter(floor=int(floor))
        except ValueError:
            pass
    return render(request, 'rooms/room_list.html', {'rooms': rooms})


def room_detail(request, pk):
    room = get_object_or_404(Room, pk=pk)
    return render(request, 'rooms/room_detail.html', {'room': room})


@login_required
def room_create(request):
    if not request.user.is_manager_or_admin():
        messages.error(request, 'Нет прав на создание комнаты')
        return redirect('room_list')
    form = RoomForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Комната создана')
        return redirect('room_list')
    return render(request, 'rooms/room_form.html', {'form': form})


@login_required
def room_update(request, pk):
    if not request.user.is_manager_or_admin():
        messages.error(request, 'Нет прав на редактирование')
        return redirect('room_list')
    room = get_object_or_404(Room, pk=pk)
    form = RoomForm(request.POST or None, request.FILES or None, instance=room)
    if form.is_valid():
        form.save()
        return redirect('room_list')
    return render(request, 'rooms/room_form.html', {'form': form})


@login_required
def room_delete(request, pk):
    if not request.user.is_manager_or_admin():
        messages.error(request, 'Нет прав на удаление')
        return redirect('room_list')
    room = get_object_or_404(Room, pk=pk)
    if request.method == 'POST':
        room.delete()
        return redirect('room_list')
    return render(request, 'rooms/room_confirm_delete.html', {'room': room})
''',

'rooms/urls.py': '''\
from django.urls import path
from . import views

urlpatterns = [
    path('', views.room_list, name='room_list'),
    path('create/', views.room_create, name='room_create'),
    path('<int:pk>/', views.room_detail, name='room_detail'),
    path('<int:pk>/edit/', views.room_update, name='room_update'),
    path('<int:pk>/delete/', views.room_delete, name='room_delete'),
]
''',

'rooms/admin.py': '''\
from django.contrib import admin
from .models import Room

admin.site.register(Room)
''',

# ---------------- bookings ----------------
'bookings/models.py': '''\
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from rooms.models import Room


class Booking(models.Model):
    STATUS_CHOICES = [
        ('active', 'Активна'),
        ('cancelled', 'Отменена'),
    ]

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='bookings')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings')
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    topic = models.CharField(max_length=200)
    participants = models.PositiveIntegerField()
    recurring_weekly = models.BooleanField(default=False)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='children')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    reminder_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'start_time']

    def clean(self):
        if self.start_time >= self.end_time:
            raise ValidationError('Время начала должно быть раньше времени окончания')
        if self.participants > self.room.capacity:
            raise ValidationError('Количество участников превышает вместимость комнаты')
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
''',

'bookings/forms.py': '''\
from django import forms
from .models import Booking


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['room', 'date', 'start_time', 'end_time', 'topic', 'participants', 'recurring_weekly']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
        }
''',

'bookings/utils.py': '''\
from django.core.mail import send_mail
from django.conf import settings
from notifications.models import Notification


def notify_booking(booking, subject, message):
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [booking.user.email], fail_silently=True)
    Notification.objects.create(user=booking.user, booking=booking, subject=subject, message=message)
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
            f'Вы забронировали {booking.room.name} на {booking.date} {booking.start_time}-{booking.end_time}.'
        )
        if booking.recurring_weekly:
            for i in range(1, 5):
                new_date = booking.date + timedelta(weeks=i)
                child = Booking(
                    room=booking.room, user=booking.user, date=new_date,
                    start_time=booking.start_time, end_time=booking.end_time,
                    topic=booking.topic, participants=booking.participants,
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
    if booking.user != request.user and not request.user.is_manager_or_admin():
        messages.error(request, 'Нет прав')
        return redirect('my_bookings')
    form = BookingForm(request.POST or None, instance=booking)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('my_bookings')
    return render(request, 'bookings/booking_form.html', {'form': form})


@login_required
def booking_cancel(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if booking.user != request.user and not request.user.is_manager_or_admin():
        messages.error(request, 'Нет прав')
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
            'backgroundColor': '#0d6efd' if b.user_id == request.user.id else '#6c757d',
            'url': f'/bookings/{b.id}/edit/',
        })
    return JsonResponse(events, safe=False)
''',

'bookings/urls.py': '''\
from django.urls import path
from . import views

urlpatterns = [
    path('create/', views.booking_create, name='booking_create'),
    path('my/', views.my_bookings, name='my_bookings'),
    path('calendar/', views.calendar_view, name='calendar'),
    path('events/', views.calendar_events, name='calendar_events'),
    path('<int:pk>/edit/', views.booking_edit, name='booking_edit'),
    path('<int:pk>/cancel/', views.booking_cancel, name='booking_cancel'),
]
''',

'bookings/admin.py': '''\
from django.contrib import admin
from .models import Booking

admin.site.register(Booking)
''',

# ---------------- notifications ----------------
'notifications/models.py': '''\
from django.conf import settings
from django.db import models
from bookings.models import Booking


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    booking = models.ForeignKey(Booking, null=True, blank=True, on_delete=models.SET_NULL)
    subject = models.CharField(max_length=255)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
''',

'notifications/admin.py': '''\
from django.contrib import admin
from .models import Notification

admin.site.register(Notification)
''',

'notifications/management/__init__.py': '',

'notifications/management/commands/__init__.py': '',

'notifications/management/commands/send_reminders.py': '''\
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
''',

# ---------------- api ----------------
'api/views.py': '''\
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from rooms.models import Room
from bookings.models import Booking


def rooms_api(request):
    data = [
        {'id': r.id, 'name': r.name, 'capacity': r.capacity, 'equipment': r.equipment, 'floor': r.floor}
        for r in Room.objects.all()
    ]
    return JsonResponse(data, safe=False)


def bookings_api(request):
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
            'topic': b.topic, 'user': b.user.username,
        }
        for b in qs
    ]
    return JsonResponse(data, safe=False)


@csrf_exempt
def booking_create_api(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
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
            participants=payload['participants'],
        )
        booking.save()
        return JsonResponse({'id': booking.id, 'status': 'created'}, status=201)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)
''',

'api/urls.py': '''\
from django.urls import path
from . import views

urlpatterns = [
    path('rooms/', views.rooms_api, name='api_rooms'),
    path('bookings/', views.bookings_api, name='api_bookings'),
    path('bookings/create/', views.booking_create_api, name='api_booking_create'),
]
''',

# ---------------- templates ----------------
'templates/base.html': '''\
<!doctype html>
<html lang="ru">
<head>
    <meta charset="utf-8">
    <title>Бронирование переговорных</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body>
<nav class="navbar navbar-expand-lg navbar-dark bg-dark mb-4">
    <div class="container">
        <a class="navbar-brand" href="{% url 'room_list' %}">Переговорные</a>
        <div class="navbar-nav ms-auto align-items-center">
            {% if user.is_authenticated %}
                <a class="nav-link" href="{% url 'calendar' %}">Календарь</a>
                <a class="nav-link" href="{% url 'my_bookings' %}">Мои брони</a>
                <a class="nav-link" href="{% url 'profile' %}">Личный кабинет</a>
                <form method="post" action="{% url 'logout' %}" style="display:inline">
                    {% csrf_token %}
                    <button type="submit" class="btn btn-link nav-link">Выйти ({{ user.username }})</button>
                </form>
            {% else %}
                <a class="nav-link" href="{% url 'login' %}">Вход</a>
                <a class="nav-link" href="{% url 'register' %}">Регистрация</a>
            {% endif %}
        </div>
    </div>
</nav>
<div class="container">
    {% for message in messages %}
        <div class="alert alert-info">{{ message }}</div>
    {% endfor %}
    {% block content %}{% endblock %}
</div>
</body>
</html>
''',

'templates/accounts/login.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2>Вход</h2>
<form method="post">{% csrf_token %}{{ form.as_p }}<button class="btn btn-primary">Войти</button></form>
{% endblock %}
''',

'templates/accounts/register.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2>Регистрация</h2>
<form method="post">{% csrf_token %}{{ form.as_p }}<button class="btn btn-primary">Зарегистрироваться</button></form>
{% endblock %}
''',

'templates/accounts/profile.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2>Личный кабинет: {{ user.username }} ({{ user.get_role_display }})</h2>
<h4>Мои брони</h4>
<ul>
{% for b in bookings %}
    <li>{{ b.room.name }} — {{ b.date }} {{ b.start_time }}-{{ b.end_time }} — {{ b.get_status_display }}</li>
{% empty %}<li>Нет броней</li>{% endfor %}
</ul>
{% endblock %}
''',

'templates/rooms/room_list.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2>Переговорные комнаты</h2>
<form method="get" class="row g-2 mb-3">
    <div class="col-auto"><input name="capacity" class="form-control" placeholder="Вместимость от"></div>
    <div class="col-auto"><input name="equipment" class="form-control" placeholder="Оборудование"></div>
    <div class="col-auto"><input name="floor" class="form-control" placeholder="Этаж"></div>
    <div class="col-auto"><button class="btn btn-secondary">Фильтр</button></div>
</form>
{% if user.is_authenticated and user.is_manager_or_admin %}
    <a href="{% url 'room_create' %}" class="btn btn-success mb-3">Добавить комнату</a>
{% endif %}
<div class="row">
{% for room in rooms %}
    <div class="col-md-4 mb-3">
        <div class="card">
            {% if room.photo %}<img src="{{ room.photo.url }}" class="card-img-top" style="height:150px;object-fit:cover">{% endif %}
            <div class="card-body">
                <h5><a href="{% url 'room_detail' room.pk %}">{{ room.name }}</a></h5>
                <p>Вместимость: {{ room.capacity }}<br>Этаж: {{ room.floor }}<br>Оборудование: {{ room.equipment }}</p>
                <a href="{% url 'booking_create' %}?room={{ room.pk }}" class="btn btn-primary btn-sm">Забронировать</a>
            </div>
        </div>
    </div>
{% empty %}
    <p>Комнат пока нет.</p>
{% endfor %}
</div>
{% endblock %}
''',

'templates/rooms/room_detail.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2>{{ room.name }}</h2>
<p>Вместимость: {{ room.capacity }}</p>
<p>Этаж: {{ room.floor }}</p>
<p>Оборудование: {{ room.equipment }}</p>
<a href="{% url 'booking_create' %}?room={{ room.pk }}" class="btn btn-primary">Забронировать</a>
{% endblock %}
''',

'templates/rooms/room_form.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2>Комната</h2>
<form method="post" enctype="multipart/form-data">{% csrf_token %}{{ form.as_p }}<button class="btn btn-primary">Сохранить</button></form>
{% endblock %}
''',

'templates/rooms/room_confirm_delete.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2>Удалить {{ room.name }}?</h2>
<form method="post">{% csrf_token %}<button class="btn btn-danger">Удалить</button></form>
{% endblock %}
''',

'templates/bookings/booking_form.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2>Бронирование</h2>
<form method="post">{% csrf_token %}{{ form.as_p }}<button class="btn btn-primary">Сохранить</button></form>
{% endblock %}
''',

'templates/bookings/my_bookings.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2>Мои брони</h2>
<table class="table">
<tr><th>Комната</th><th>Дата</th><th>Время</th><th>Тема</th><th>Статус</th><th></th></tr>
{% for b in bookings %}
<tr>
    <td>{{ b.room.name }}</td><td>{{ b.date }}</td><td>{{ b.start_time }}-{{ b.end_time }}</td>
    <td>{{ b.topic }}</td><td>{{ b.get_status_display }}</td>
    <td>
        <a href="{% url 'booking_edit' b.pk %}" class="btn btn-sm btn-warning">Изменить</a>
        {% if b.status == 'active' %}<a href="{% url 'booking_cancel' b.pk %}" class="btn btn-sm btn-danger">Отменить</a>{% endif %}
    </td>
</tr>
{% empty %}<tr><td colspan="6">Нет броней</td></tr>{% endfor %}
</table>
{% endblock %}
''',

'templates/bookings/booking_confirm_cancel.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2>Отменить бронь {{ booking }}?</h2>
<form method="post">{% csrf_token %}<button class="btn btn-danger">Отменить</button></form>
{% endblock %}
''',

'templates/bookings/calendar.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2>Календарь занятости</h2>
<select id="roomFilter" class="form-select mb-3" style="max-width:300px">
    <option value="">Все комнаты</option>
    {% for r in rooms %}<option value="{{ r.id }}">{{ r.name }}</option>{% endfor %}
</select>
<div id="calendar"></div>
<script src="https://cdn.jsdelivr.net/npm/fullcalendar@6.1.11/index.global.min.js"></script>
<script>
document.addEventListener('DOMContentLoaded', function() {
    const calendar = new FullCalendar.Calendar(document.getElementById('calendar'), {
        initialView: 'timeGridWeek',
        headerToolbar: { left: 'prev,next today', center: 'title', right: 'dayGridMonth,timeGridWeek,timeGridDay' },
        events: function(info, success, failure) {
            const room = document.getElementById('roomFilter').value;
            fetch(`/bookings/events/?start=${info.startStr}&end=${info.endStr}&room=${room}`)
                .then(r => r.json()).then(success).catch(failure);
        }
    });
    calendar.render();
    document.getElementById('roomFilter').addEventListener('change', () => calendar.refetchEvents());
});
</script>
{% endblock %}
''',

# ---------------- requirements.txt ----------------
'requirements.txt': '''\
Django>=5.0
Pillow>=10.0
''',
}

for path, content in FILES.items():
    p = BASE / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8')
    print(f'  wrote {path}')

print(f'\nOK: {len(FILES)} files written.')
print('Next: python manage.py makemigrations && python manage.py migrate')