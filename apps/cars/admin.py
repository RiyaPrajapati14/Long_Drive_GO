from django.contrib import admin
from .models import WebCar


@admin.register(WebCar)
class WebCarAdmin(admin.ModelAdmin):
    list_display = ('registration_number', 'make', 'model', 'year', 'category', 'hub', 'daily_rate', 'status', 'is_active')
    list_filter = ('category', 'transmission', 'fuel_type', 'status', 'is_active', 'hub')
    search_fields = ('registration_number', 'vin', 'make', 'model')
