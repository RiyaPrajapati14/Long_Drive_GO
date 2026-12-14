from django.contrib import admin
from .models import WebHub


@admin.register(WebHub)
class WebHubAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'city', 'state', 'phone_number', 'is_active')
    list_filter = ('city', 'state', 'is_active')
    search_fields = ('code', 'name', 'city', 'address_line1')
