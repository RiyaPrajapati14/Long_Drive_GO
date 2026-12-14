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
