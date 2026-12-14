from django.contrib import admin
from .models import WebHandover


@admin.register(WebHandover)
class WebHandoverAdmin(admin.ModelAdmin):
    list_display = ('booking', 'handover_type', 'staff', 'handover_datetime', 'mileage', 'fuel_level', 'additional_charges', 'is_confirmed')
    list_filter = ('handover_type', 'is_confirmed')
    search_fields = ('booking__booking_reference', 'staff__username')
