import uuid
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q


class WebBooking(models.Model):
    """Represents a customer vehicle reservation between pickup and drop-off hubs."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        APPROVED = 'approved', 'Approved'
        ACTIVE = 'active', 'Active'
        COMPLETED = 'completed', 'Completed'
        REJECTED = 'rejected', 'Rejected'
        CANCELLED = 'cancelled', 'Cancelled'

    booking_reference = models.CharField(
        max_length=24,
        unique=True,
        editable=False,
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='bookings',
    )
    car = models.ForeignKey(
        'cars.WebCar',
        on_delete=models.PROTECT,
        related_name='bookings',
    )
    pickup_hub = models.ForeignKey(
        'hubs.WebHub',
        on_delete=models.PROTECT,
        related_name='pickup_bookings',
    )
    dropoff_hub = models.ForeignKey(
        'hubs.WebHub',
        on_delete=models.PROTECT,
        related_name='dropoff_bookings',
    )
    pickup_datetime = models.DateTimeField()
    return_datetime = models.DateTimeField()
    total_days = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    daily_rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    total_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_bookings',
    )
    cancellation_reason = models.TextField(blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    customer_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'web_bookings'
        ordering = ['-created_at']
        verbose_name = 'Web Booking'
        verbose_name_plural = 'Web Bookings'
        constraints = [
            models.CheckConstraint(
                condition=Q(return_datetime__gt=F('pickup_datetime')),
                name='booking_return_after_pickup',
            ),
        ]

    def clean(self):
        super().clean()
        if (
            self.pickup_datetime
            and self.return_datetime
            and self.return_datetime <= self.pickup_datetime
        ):
            raise ValidationError(
                {'return_datetime': 'Return date and time must be after pickup date and time.'}
            )

    def save(self, *args, **kwargs):
        if not self.booking_reference:
            self.booking_reference = f'LDG-{uuid.uuid4().hex[:10].upper()}'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.booking_reference} - {self.car}'
