from decimal import Decimal
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class WebHandover(models.Model):
    """Records vehicle inspection and custody details at pickup or return."""

    class HandoverType(models.TextChoices):
        PICKUP = 'pickup', 'Pickup'
        RETURN = 'return', 'Return'

    booking = models.ForeignKey(
        'bookings.WebBooking',
        on_delete=models.PROTECT,
        related_name='handovers',
    )
    staff = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='handled_handovers',
    )
    handover_type = models.CharField(
        max_length=10,
        choices=HandoverType.choices,
    )
    handover_datetime = models.DateTimeField()
    mileage = models.PositiveIntegerField()
    fuel_level = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Fuel level percentage (0-100).',
    )
    vehicle_condition = models.TextField()
    damages_reported = models.TextField(blank=True)
    additional_charges = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    inspection_image = models.ImageField(
        upload_to='handovers/inspections/',
        null=True,
        blank=True,
    )
    is_confirmed = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'web_handovers'
        ordering = ['-handover_datetime']
        verbose_name = 'Web Handover'
        verbose_name_plural = 'Web Handovers'
        constraints = [
            models.UniqueConstraint(
                fields=['booking', 'handover_type'],
                name='unique_booking_handover_type',
            ),
        ]

    def __str__(self):
        return f'{self.booking.booking_reference} - {self.get_handover_type_display()}'
