from django.db import models


class WebHub(models.Model):
    """Represents a physical LongDriveGo vehicle pickup and drop-off hub."""

    name = models.CharField(max_length=150)
    code = models.CharField(max_length=20, unique=True)
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100, default='India')
    phone_number = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    opening_time = models.TimeField(null=True, blank=True)
    closing_time = models.TimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'web_hubs'
        ordering = ['city', 'name']
        verbose_name = 'Web Hub'
        verbose_name_plural = 'Web Hubs'

    def __str__(self):
        return f'{self.name} ({self.code})'
