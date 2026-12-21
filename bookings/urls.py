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
