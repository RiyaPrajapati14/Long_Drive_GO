from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'assigned_hub', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'assigned_hub')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('LongDriveGo Profile', {
            'fields': ('role', 'phone_number', 'address', 'driver_license_number', 'assigned_hub', 'profile_image'),
        }),
    )
