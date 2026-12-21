import sys
from pathlib import Path

BASE = Path.cwd()
if not (BASE / 'manage.py').exists():
    print('ERROR: run from examfolder (where manage.py is).')
    sys.exit(1)

FILES = {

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

EMAIL_BACKEND = 'notifications.backend.ReadableConsoleEmailBackend'
DEFAULT_FROM_EMAIL = 'noreply@exam.local'
''',

'notifications/backend.py': '''\
import sys
from django.core.mail.backends.base import BaseEmailBackend


class ReadableConsoleEmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        count = 0
        for message in email_messages:
            print('\\n' + '=' * 64)
            print('УВЕДОМЛЕНИЕ (консольный email backend)')
            print(f'Кому: {", ".join(message.to)}')
            print(f'От: {message.from_email}')
            print(f'Тема: {message.subject}')
            print('-' * 64)
            print(message.body)
            print('=' * 64 + '\\n')
            sys.stdout.flush()
            count += 1
        return count
''',

'accounts/forms.py': '''\
from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label='Email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop('usable_password', None)
        labels = {
            'username': 'Имя пользователя',
            'password1': 'Пароль',
            'password2': 'Подтверждение пароля',
        }
        for name, field in self.fields.items():
            field.label = labels.get(name, field.label)
            css = 'form-check-input' if isinstance(field.widget, forms.CheckboxInput) else 'form-control'
            field.widget.attrs['class'] = css
            if name == 'username':
                field.widget.attrs['placeholder'] = 'Логин для входа'
            if name == 'email':
                field.widget.attrs['placeholder'] = 'name@company.ru'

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

'rooms/models.py': '''\
from django.db import models


class Room(models.Model):
    name = models.CharField('Название комнаты', max_length=100)
    capacity = models.PositiveIntegerField('Вместимость (чел.)')
    equipment = models.TextField(
        'Оборудование',
        blank=True,
        help_text='Например: проектор, маркерная доска, ВКС, флипчарт',
    )
    description = models.TextField(
        'Описание комнаты',
        blank=True,
        help_text='Особенности помещения, расположение, правила использования',
    )
    floor = models.IntegerField('Этаж')
    photo = models.ImageField(
        'Фото комнаты (превью и карточка)',
        upload_to='rooms/',
        blank=True,
        null=True,
        help_text='Загрузите фото интерьера (jpg/png). Используется как превью в списке и крупное фото на странице комнаты.',
    )

    class Meta:
        verbose_name = 'Переговорная комната'
        verbose_name_plural = 'Переговорные комнаты'
        ordering = ['name']

    def __str__(self):
        return f'{self.name} (эт. {self.floor}, до {self.capacity} чел.)'
''',

'rooms/forms.py': '''\
from django import forms
from .models import Room


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ['name', 'capacity', 'equipment', 'floor', 'photo', 'description']
        widgets = {
            'equipment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Проектор, доска, микрофон...'}),
            'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Расположение, особенности, правила'}),
            'name': forms.TextInput(attrs={'placeholder': 'Например: Конференц-зал №1'}),
            'capacity': forms.NumberInput(attrs={'min': 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            css = 'form-check-input' if isinstance(field.widget, forms.CheckboxInput) else 'form-control'
            field.widget.attrs['class'] = css
''',

'rooms/views.py': '''\
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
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
    now_date = timezone.localdate()
    now_time = timezone.localtime().time()
    bookings = list(
        room.bookings.filter(status='active')
        .select_related('user')
        .order_by('date', 'start_time')
    )
    current_bookings = [
        b for b in bookings
        if b.date == now_date and b.start_time <= now_time <= b.end_time
    ]
    upcoming_bookings = [
        b for b in bookings
        if (b.date > now_date) or (b.date == now_date and b.start_time > now_time)
    ][:20]
    return render(request, 'rooms/room_detail.html', {
        'room': room,
        'current_bookings': current_bookings,
        'upcoming_bookings': upcoming_bookings,
    })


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
        messages.success(request, 'Комната обновлена')
        return redirect('room_detail', pk=room.pk)
    return render(request, 'rooms/room_form.html', {'form': form, 'room': room})


@login_required
def room_delete(request, pk):
    if not request.user.is_manager_or_admin():
        messages.error(request, 'Нет прав на удаление')
        return redirect('room_list')
    room = get_object_or_404(Room, pk=pk)
    if request.method == 'POST':
        room.delete()
        messages.success(request, 'Комната удалена')
        return redirect('room_list')
    return render(request, 'rooms/room_confirm_delete.html', {'room': room})
''',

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
''',

'bookings/forms.py': '''\
from django import forms
from .models import Booking


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['room', 'date', 'start_time', 'end_time', 'topic', 'host', 'participants', 'description', 'recurring_weekly']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
            'topic': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Кратко: тема совещания / мероприятия'}),
            'host': forms.TextInput(attrs={'placeholder': 'Кто организует (ФИО / отдел)'}),
            'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Подробности, повестка, участники'}),
            'participants': forms.NumberInput(attrs={'min': 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            css = 'form-check-input' if isinstance(field.widget, forms.CheckboxInput) else 'form-control'
            field.widget.attrs['class'] = css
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
    if booking.user != request.user and not request.user.is_manager_or_admin():
        messages.error(request, 'Нет прав')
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

'templates/base.html': '''\
<!doctype html>
<html lang="ru">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Бронирование переговорных</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body {
            background: #f4f7fb;
            color: #1e293b;
            font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
        }
        .navbar {
            background: linear-gradient(135deg, #1e293b, #334155) !important;
            border-radius: 0 0 1.5rem 1.5rem;
            box-shadow: 0 6px 24px rgba(15, 23, 42, 0.15);
        }
        .navbar-brand { font-weight: 700; letter-spacing: .3px; }
        .nav-link { border-radius: 999px; padding: .4rem .9rem !important; transition: background .15s; }
        .nav-link:hover { background: rgba(255,255,255,.12); }
        .card {
            border: none;
            border-radius: 1.25rem;
            box-shadow: 0 6px 22px rgba(15, 23, 42, 0.07);
            overflow: hidden;
            transition: transform .15s, box-shadow .15s;
        }
        .card:hover { transform: translateY(-2px); box-shadow: 0 10px 28px rgba(15, 23, 42, 0.11); }
        .btn { border-radius: 999px !important; padding: .45rem 1.1rem; }
        .btn-sm { border-radius: 999px !important; }
        .form-control, .form-select {
            border-radius: .85rem;
            padding: .55rem .9rem;
            border-color: #dbe3ef;
        }
        .form-control:focus, .form-select:focus {
            box-shadow: 0 0 0 .2rem rgba(37, 99, 235, .15);
            border-color: #93c5fd;
        }
        textarea.form-control { min-height: 84px; }
        .alert { border: none; border-radius: 1rem; }
        .table { --bs-table-bg: transparent; }
        .table thead th { border-bottom: 2px solid #e2e8f0; color: #475569; font-weight: 600; }
        .table td, .table th { vertical-align: middle; }
        .rounded-img { border-radius: 1rem; }
        /* FullCalendar softer theme */
        .fc {
            --fc-border-color: #e6ecf5;
            --fc-today-bg-color: rgba(37, 99, 235, 0.06);
            --fc-button-bg-color: #eef2f9;
            --fc-button-border-color: transparent;
            --fc-button-text-color: #334155;
            --fc-button-hover-bg-color: #dbe4f3;
            --fc-button-hover-border-color: transparent;
            --fc-button-active-bg-color: #2563eb;
            --fc-button-active-border-color: transparent;
            --fc-neutral-bg-color: #f8fafc;
            font-family: inherit;
            background: #ffffff;
            padding: 1rem;
            border-radius: 1.25rem;
            box-shadow: 0 6px 22px rgba(15, 23, 42, 0.07);
        }
        .fc .fc-button {
            border-radius: 999px !important;
            padding: .4rem .9rem;
            box-shadow: none !important;
            font-weight: 500;
        }
        .fc-theme-standard td, .fc-theme-standard th { border-color: #e9eef7; }
        .fc-col-header-cell-cushion,
        .fc-daygrid-day-number,
        .fc-timegrid-slot-label-cushion {
            color: #475569 !important;
            text-decoration: none !important;
            font-weight: 500;
        }
        .fc-col-header-cell-cushion:hover,
        .fc-daygrid-day-number:hover { color: #2563eb !important; }
        .fc-event {
            border-radius: .55rem !important;
            border: none !important;
            padding: 2px 6px;
            font-size: .85rem;
        }
        .fc-scrollgrid { border-radius: .75rem; overflow: hidden; }
        .legend-dot {
            display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: 6px;
        }
    </style>
</head>
<body>
<nav class="navbar navbar-expand-lg navbar-dark mb-4">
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
<div class="container pb-5">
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
<div class="row justify-content-center">
  <div class="col-md-6 col-lg-5">
    <div class="card p-4">
      <h2 class="mb-3">Вход</h2>
      <form method="post">{% csrf_token %}{{ form.as_p }}<button class="btn btn-primary w-100">Войти</button></form>
      <p class="mt-3 mb-0 text-muted">Нет аккаунта? <a href="{% url 'register' %}">Зарегистрироваться</a></p>
    </div>
  </div>
</div>
{% endblock %}
''',

'templates/accounts/register.html': '''\
{% extends 'base.html' %}
{% block content %}
<div class="row justify-content-center">
  <div class="col-md-7 col-lg-6">
    <div class="card p-4">
      <h2 class="mb-3">Регистрация</h2>
      <form method="post">{% csrf_token %}{{ form.as_p }}<button class="btn btn-primary w-100">Зарегистрироваться</button></form>
    </div>
  </div>
</div>
{% endblock %}
''',

'templates/accounts/profile.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2 class="mb-3">Личный кабинет: {{ user.username }} <span class="text-muted fs-5">({{ user.get_role_display }})</span></h2>
<div class="card p-4">
  <h4>Мои брони</h4>
  <ul class="list-group list-group-flush">
  {% for b in bookings %}
    <li class="list-group-item px-0">
      <strong>{{ b.room.name }}</strong> — {{ b.date }} {{ b.start_time }}-{{ b.end_time }} — {{ b.get_status_display }}
      <div class="text-muted small">{{ b.topic }}{% if b.host %} · Организатор: {{ b.host }}{% endif %}</div>
    </li>
  {% empty %}
    <li class="list-group-item px-0">Нет броней</li>
  {% endfor %}
  </ul>
</div>
{% endblock %}
''',

'templates/rooms/room_list.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2 class="mb-3">Переговорные комнаты</h2>
<form method="get" class="row g-2 mb-4">
    <div class="col-auto"><input name="capacity" value="{{ request.GET.capacity }}" class="form-control" placeholder="Вместимость от"></div>
    <div class="col-auto"><input name="equipment" value="{{ request.GET.equipment }}" class="form-control" placeholder="Оборудование"></div>
    <div class="col-auto"><input name="floor" value="{{ request.GET.floor }}" class="form-control" placeholder="Этаж"></div>
    <div class="col-auto"><button class="btn btn-secondary">Фильтр</button></div>
</form>
{% if user.is_authenticated and user.is_manager_or_admin %}
    <a href="{% url 'room_create' %}" class="btn btn-success mb-3">Добавить комнату</a>
{% endif %}
<div class="row g-4">
{% for room in rooms %}
    <div class="col-md-6 col-lg-4">
        <div class="card h-100">
            {% if room.photo %}
                <img src="{{ room.photo.url }}" class="card-img-top" style="height:190px;object-fit:cover" alt="{{ room.name }}">
            {% else %}
                <div class="d-flex align-items-center justify-content-center bg-light text-muted" style="height:150px">Нет фото</div>
            {% endif %}
            <div class="card-body d-flex flex-column">
                <h5 class="mb-2"><a href="{% url 'room_detail' room.pk %}" class="text-decoration-none">{{ room.name }}</a></h5>
                <p class="mb-2 text-muted small">Вместимость: {{ room.capacity }} чел. · Этаж: {{ room.floor }}</p>
                <p class="mb-3">{{ room.equipment|default:"Оборудование не указано"|linebreaksbr }}</p>
                <div class="mt-auto d-flex gap-2">
                    <a href="{% url 'booking_create' %}?room={{ room.pk }}" class="btn btn-primary btn-sm">Забронировать</a>
                    <a href="{% url 'room_detail' room.pk %}" class="btn btn-outline-secondary btn-sm">Подробнее</a>
                </div>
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
<div class="card mb-4">
  {% if room.photo %}
    <img src="{{ room.photo.url }}" class="w-100" style="max-height:420px;object-fit:cover" alt="{{ room.name }}">
  {% endif %}
  <div class="card-body p-4">
    <div class="d-flex flex-wrap justify-content-between align-items-start gap-2">
      <div>
        <h2 class="mb-1">{{ room.name }}</h2>
        <p class="text-muted mb-3">Этаж {{ room.floor }} · до {{ room.capacity }} чел.</p>
      </div>
      <div class="d-flex gap-2">
        <a href="{% url 'booking_create' %}?room={{ room.pk }}" class="btn btn-primary">Забронировать</a>
        {% if user.is_authenticated and user.is_manager_or_admin %}
          <a href="{% url 'room_update' room.pk %}" class="btn btn-outline-secondary">Редактировать</a>
        {% endif %}
      </div>
    </div>
    <h5>Оборудование</h5>
    <p>{{ room.equipment|default:"Не указано"|linebreaksbr }}</p>
    {% if room.description %}
      <h5>Описание</h5>
      <p>{{ room.description|linebreaksbr }}</p>
    {% endif %}
  </div>
</div>

{% if current_bookings %}
<div class="card p-4 mb-4">
  <h4 class="text-primary">Сейчас в комнате</h4>
  {% for b in current_bookings %}
    <div class="mb-2">
      <strong>{{ b.topic }}</strong> ({{ b.start_time }}–{{ b.end_time }})
      <div class="small text-muted">
        Организатор: {{ b.host|default:"не указан" }} · Автор брони: {{ b.user.username }} · Участников: {{ b.participants }}
      </div>
      {% if b.description %}<div class="small">{{ b.description }}</div>{% endif %}
    </div>
  {% endfor %}
</div>
{% endif %}

<div class="card p-4">
  <h4>Ближайшие бронирования</h4>
  {% if upcoming_bookings %}
  <div class="table-responsive">
    <table class="table mb-0">
      <thead>
        <tr><th>Дата</th><th>Время</th><th>Тема</th><th>Организатор</th><th>Автор</th><th>Участники</th></tr>
      </thead>
      <tbody>
      {% for b in upcoming_bookings %}
        <tr>
          <td>{{ b.date }}</td>
          <td>{{ b.start_time }}–{{ b.end_time }}</td>
          <td>
            <strong>{{ b.topic }}</strong>
            {% if b.description %}<div class="small text-muted">{{ b.description }}</div>{% endif %}
          </td>
          <td>{{ b.host|default:"—" }}</td>
          <td>{{ b.user.username }}</td>
          <td>{{ b.participants }}</td>
        </tr>
      {% endfor %}
      </tbody>
    </table>
  </div>
  {% else %}
    <p class="mb-0 text-muted">Нет запланированных броней.</p>
  {% endif %}
</div>
{% endblock %}
''',

'templates/rooms/room_form.html': '''\
{% extends 'base.html' %}
{% block content %}
<div class="row justify-content-center">
  <div class="col-lg-8">
    <div class="card p-4">
      <h2 class="mb-3">{% if room %}Редактирование комнаты{% else %}Новая комната{% endif %}</h2>
      <form method="post" enctype="multipart/form-data">
        {% csrf_token %}
        {{ form.as_p }}
        <button class="btn btn-primary">Сохранить</button>
        <a href="{% url 'room_list' %}" class="btn btn-outline-secondary">Назад</a>
      </form>
    </div>
  </div>
</div>
{% endblock %}
''',

'templates/bookings/booking_form.html': '''\
{% extends 'base.html' %}
{% block content %}
<div class="row justify-content-center">
  <div class="col-lg-8">
    <div class="card p-4">
      <h2 class="mb-3">Бронирование комнаты</h2>
      <form method="post">
        {% csrf_token %}
        {{ form.as_p }}
        <button class="btn btn-primary">Сохранить бронь</button>
        <a href="{% url 'my_bookings' %}" class="btn btn-outline-secondary">Мои брони</a>
      </form>
    </div>
  </div>
</div>
{% endblock %}
''',

'templates/bookings/my_bookings.html': '''\
{% extends 'base.html' %}
{% block content %}
<h2 class="mb-3">Мои брони</h2>
<div class="card p-3">
<table class="table mb-0">
<tr><th>Комната</th><th>Дата</th><th>Время</th><th>Тема</th><th>Организатор</th><th>Статус</th><th></th></tr>
{% for b in bookings %}
<tr>
    <td><a href="{% url 'room_detail' b.room.pk %}">{{ b.room.name }}</a></td>
    <td>{{ b.date }}</td>
    <td>{{ b.start_time }}–{{ b.end_time }}</td>
    <td>
        <strong>{{ b.topic }}</strong>
        {% if b.description %}<div class="small text-muted">{{ b.description }}</div>{% endif %}
    </td>
    <td>{{ b.host|default:"—" }}</td>
    <td>{{ b.get_status_display }}</td>
    <td class="text-nowrap">
        <a href="{% url 'booking_edit' b.pk %}" class="btn btn-sm btn-warning">Изменить</a>
        {% if b.status == 'active' %}<a href="{% url 'booking_cancel' b.pk %}" class="btn btn-sm btn-danger">Отменить</a>{% endif %}
    </td>
</tr>
{% empty %}<tr><td colspan="7">Нет броней</td></tr>{% endfor %}
</table>
</div>
{% endblock %}
''',

'templates/bookings/calendar.html': '''\
{% extends 'base.html' %}
{% block content %}
<div class="d-flex flex-wrap justify-content-between align-items-center mb-3 gap-2">
  <h2 class="mb-0">Календарь занятости</h2>
  <div class="d-flex align-items-center gap-3">
    <span class="small"><span class="legend-dot" style="background:#2563eb"></span>Мои брони</span>
    <span class="small"><span class="legend-dot" style="background:#64748b"></span>Чужие брони</span>
  </div>
</div>
<select id="roomFilter" class="form-select mb-3" style="max-width:320px">
    <option value="">Все комнаты</option>
    {% for r in rooms %}<option value="{{ r.id }}">{{ r.name }}</option>{% endfor %}
</select>
<div id="calendar"></div>
<script src="https://cdn.jsdelivr.net/npm/fullcalendar@6.1.11/index.global.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/fullcalendar@6.1.11/locales-all.global.min.js"></script>
<script>
document.addEventListener('DOMContentLoaded', function() {
    const calendar = new FullCalendar.Calendar(document.getElementById('calendar'), {
        initialView: 'timeGridWeek',
        locale: 'ru',
        firstDay: 1,
        slotMinTime: '07:00:00',
        slotMaxTime: '22:00:00',
        allDaySlot: false,
        nowIndicator: true,
        height: 'auto',
        headerToolbar: {
            left: 'prev,next today',
            center: 'title',
            right: 'dayGridMonth,timeGridWeek,timeGridDay'
        },
        buttonText: {
            today: 'Сегодня',
            month: 'Месяц',
            week: 'Неделя',
            day: 'День'
        },
        events: function(info, success, failure) {
            const room = document.getElementById('roomFilter').value;
            fetch(`/bookings/events/?start=${info.startStr}&end=${info.endStr}&room=${room}`)
                .then(r => r.json()).then(success).catch(failure);
        },
        eventDidMount: function(info) {
            const p = info.event.extendedProps || {};
            info.el.title = `${info.event.title}\\nОрганизатор: ${p.host}\\nУчастников: ${p.participants}\\nАвтор: ${p.author}\\n${p.description}`;
        }
    });
    calendar.render();
    document.getElementById('roomFilter').addEventListener('change', () => calendar.refetchEvents());
});
</script>
{% endblock %}
''',
}

for path, content in FILES.items():
    p = BASE / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8')
    print(f'  updated {path}')

print(f'\nOK: {len(FILES)} files updated.')
print('Next: python manage.py makemigrations && python manage.py migrate')