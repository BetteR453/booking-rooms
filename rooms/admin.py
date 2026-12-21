from django.contrib import admin
from .models import Room


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'capacity', 'floor', 'equipment')
    list_filter = ('floor', 'capacity')
    search_fields = ('name', 'equipment', 'description')
