from django.contrib import admin
from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('subject', 'user', 'booking', 'created_at', 'sent_at')
    list_filter = ('created_at',)
    search_fields = ('subject', 'message', 'user__username')
