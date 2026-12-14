from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import Notification, SystemSetting, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'assigned_hub', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'assigned_hub')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('LongDriveGo Profile', {
            'fields': ('role', 'phone_number', 'address', 'driver_license_number', 'assigned_hub', 'profile_image'),
        }),
    )


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'category', 'is_read', 'created_at')
    list_filter = ('category', 'is_read')
    search_fields = ('user__username', 'title', 'message')


@admin.register(SystemSetting)
class SystemSettingAdmin(admin.ModelAdmin):
    list_display = ('company_name', 'support_email', 'cancellation_cutoff_hours', 'maintenance_mode', 'updated_at')
