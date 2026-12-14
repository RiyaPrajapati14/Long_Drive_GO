from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user account supporting customer, staff, and admin roles."""

    class Role(models.TextChoices):
        CUSTOMER = 'customer', 'Customer'
        STAFF = 'staff', 'Staff'
        ADMIN = 'admin', 'Admin'

    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CUSTOMER,
    )
    phone_number = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    driver_license_number = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True,
    )
    assigned_hub = models.ForeignKey(
        'hubs.WebHub',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='staff_members',
    )
    profile_image = models.ImageField(
        upload_to='users/profiles/',
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'users'
        ordering = ['-created_at']
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def clean(self):
        super().clean()
        if self.email:
            self.email = self.email.strip().lower()
        if self.driver_license_number == '':
            self.driver_license_number = None

    def __str__(self):
        return f'{self.username} ({self.get_role_display()})'


class Notification(models.Model):
    """Stores user notifications for bookings, handovers, and account events."""

    class Category(models.TextChoices):
        BOOKING = 'booking', 'Booking'
        HANDOVER = 'handover', 'Handover'
        SYSTEM = 'system', 'System'

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    title = models.CharField(max_length=160)
    message = models.TextField()
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.SYSTEM,
    )
    related_booking = models.ForeignKey(
        'bookings.WebBooking',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications',
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'web_notifications'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username}: {self.title}'


class SystemSetting(models.Model):
    """Singleton-style platform configuration managed from Web Admin."""

    company_name = models.CharField(max_length=120, default='LongDriveGo')
    support_email = models.EmailField(default='support@longdrivego.local')
    support_phone = models.CharField(max_length=30, default='+91 8000-450-120')
    currency_symbol = models.CharField(max_length=8, default='₹')
    cancellation_cutoff_hours = models.PositiveIntegerField(default=2)
    maintenance_mode = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'web_system_settings'
        verbose_name = 'System Setting'
        verbose_name_plural = 'System Settings'

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return f'{self.company_name} Settings'
