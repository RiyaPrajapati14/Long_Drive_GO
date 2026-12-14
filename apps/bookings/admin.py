from django.contrib import admin
from .models import WebBooking


@admin.register(WebBooking)
class WebBookingAdmin(admin.ModelAdmin):
    list_display = ('booking_reference', 'customer', 'car', 'pickup_hub', 'dropoff_hub', 'pickup_datetime', 'return_datetime', 'status', 'total_price')
    list_filter = ('status', 'pickup_hub', 'dropoff_hub')
    search_fields = ('booking_reference', 'customer__username', 'customer__email', 'car__registration_number')
