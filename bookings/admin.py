from django.contrib import admin
from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('room', 'date', 'start_time', 'end_time', 'topic', 'user', 'participants', 'status')
    list_filter = ('status', 'date', 'room', 'recurring_weekly')
    search_fields = ('topic', 'host', 'description', 'user__username')
