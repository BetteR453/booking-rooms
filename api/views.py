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
