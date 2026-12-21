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
