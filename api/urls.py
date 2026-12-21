from django.urls import path
from . import views

urlpatterns = [
    path('rooms/', views.rooms_api, name='api_rooms'),
    path('bookings/', views.bookings_api, name='api_bookings'),
]
