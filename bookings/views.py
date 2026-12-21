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
            f'Вы забронировали {booking.room.name} на {booking.date} {booking.start_time}-{booking.end_time}.\n'
            f'Тема: {booking.topic}\nОрганизатор: {booking.host or "не указан"}\n'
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
