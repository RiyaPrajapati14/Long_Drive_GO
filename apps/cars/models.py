from decimal import Decimal
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class WebCar(models.Model):
    """Represents a rental vehicle assigned to a LongDriveGo hub."""

    class Category(models.TextChoices):
        HATCHBACK = 'hatchback', 'Hatchback'
        SEDAN = 'sedan', 'Sedan'
        SUV = 'suv', 'SUV'
        MPV = 'mpv', 'MPV'
        LUXURY = 'luxury', 'Luxury'
        ELECTRIC = 'electric', 'Electric'

    class Transmission(models.TextChoices):
        AUTOMATIC = 'automatic', 'Automatic'
        MANUAL = 'manual', 'Manual'

    class FuelType(models.TextChoices):
        PETROL = 'petrol', 'Petrol'
        DIESEL = 'diesel', 'Diesel'
        ELECTRIC = 'electric', 'Electric'
        HYBRID = 'hybrid', 'Hybrid'
        CNG = 'cng', 'CNG'

    class Status(models.TextChoices):
        AVAILABLE = 'available', 'Available'
        RENTED = 'rented', 'Rented'
        MAINTENANCE = 'maintenance', 'Maintenance'
        INACTIVE = 'inactive', 'Inactive'

    hub = models.ForeignKey(
        'hubs.WebHub',
        on_delete=models.PROTECT,
        related_name='cars',
    )
    make = models.CharField(max_length=100)
    model = models.CharField(max_length=100)
    year = models.PositiveIntegerField(
        validators=[MinValueValidator(1990), MaxValueValidator(2100)],
    )
    registration_number = models.CharField(max_length=30, unique=True)
    vin = models.CharField(max_length=32, unique=True, null=True, blank=True)
    category = models.CharField(
        max_length=30,
        choices=Category.choices,
        default=Category.SEDAN,
    )
    transmission = models.CharField(
        max_length=20,
        choices=Transmission.choices,
        default=Transmission.AUTOMATIC,
    )
    fuel_type = models.CharField(
        max_length=20,
        choices=FuelType.choices,
        default=FuelType.PETROL,
    )
    seating_capacity = models.PositiveSmallIntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(15)],
    )
    color = models.CharField(max_length=40, blank=True)
    mileage = models.PositiveIntegerField(default=0)
    daily_rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    security_deposit = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    image = models.ImageField(upload_to='cars/', null=True, blank=True)
    description = models.TextField(blank=True)
    specifications = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'web_cars'
        ordering = ['make', 'model', '-year']
        verbose_name = 'Web Car'
        verbose_name_plural = 'Web Cars'

    def clean(self):
        super().clean()
        if self.vin == '':
            self.vin = None
        if self.registration_number:
            self.registration_number = self.registration_number.strip().upper()

    def __str__(self):
        return f'{self.year} {self.make} {self.model} ({self.registration_number})'
