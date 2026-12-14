from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.bookings.models import WebBooking
from apps.cars.models import WebCar
from apps.users.models import Notification
from .models import WebHandover


@transaction.atomic
def record_pickup_handover(
    *,
    booking_id,
    staff,
    mileage,
    fuel_level,
    vehicle_condition,
    handover_datetime=None,
    damages_reported='',
    inspection_image=None,
):
    """Verify an approved booking and record vehicle pickup handover."""
    booking = (
        WebBooking.objects.select_for_update()
        .select_related('car', 'customer', 'pickup_hub')
        .filter(pk=booking_id)
        .first()
    )
    if not booking:
        raise ValidationError('Booking not found.')
    if booking.status != WebBooking.Status.APPROVED:
        raise ValidationError('Pickup handover is only allowed for approved bookings.')
    if WebHandover.objects.filter(booking=booking, handover_type=WebHandover.HandoverType.PICKUP).exists():
        raise ValidationError('Pickup handover has already been recorded for this booking.')

    handover = WebHandover.objects.create(
        booking=booking,
        staff=staff,
        handover_type=WebHandover.HandoverType.PICKUP,
        handover_datetime=handover_datetime or timezone.now(),
        mileage=mileage,
        fuel_level=fuel_level,
        vehicle_condition=vehicle_condition,
        damages_reported=damages_reported or '',
        additional_charges=Decimal('0.00'),
        inspection_image=inspection_image,
        is_confirmed=True,
    )

    booking.status = WebBooking.Status.ACTIVE
    booking.save(update_fields=['status', 'updated_at'])

    car = WebCar.objects.select_for_update().get(pk=booking.car_id)
    car.status = WebCar.Status.RENTED
    if mileage > car.mileage:
        car.mileage = mileage
    car.save(update_fields=['status', 'mileage', 'updated_at'])

    Notification.objects.create(
        user=booking.customer,
        title=f'Vehicle Picked Up ({booking.booking_reference})',
        message=f'{car.year} {car.make} {car.model} handed over at {booking.pickup_hub.name}. Enjoy your drive!',
        category=Notification.Category.HANDOVER,
        related_booking=booking,
    )
    return handover


@transaction.atomic
def record_return_handover(
    *,
    booking_id,
    staff,
    mileage,
    fuel_level,
    vehicle_condition,
    handover_datetime=None,
    damages_reported='',
    additional_charges=Decimal('0.00'),
    inspection_image=None,
    mark_maintenance=False,
):
    """Record vehicle return inspection, update fleet state, and complete the booking."""
    booking = (
        WebBooking.objects.select_for_update()
        .select_related('car', 'customer', 'dropoff_hub')
        .filter(pk=booking_id)
        .first()
    )
    if not booking:
        raise ValidationError('Booking not found.')
    if booking.status != WebBooking.Status.ACTIVE:
        raise ValidationError('Return handover is only allowed for active rentals.')

    pickup = WebHandover.objects.filter(
        booking=booking,
        handover_type=WebHandover.HandoverType.PICKUP,
    ).first()
    if not pickup:
        raise ValidationError('Cannot record return before pickup handover exists.')
    if mileage < pickup.mileage:
        raise ValidationError(
            f'Return mileage ({mileage}) cannot be less than pickup mileage ({pickup.mileage}).'
        )
    if WebHandover.objects.filter(booking=booking, handover_type=WebHandover.HandoverType.RETURN).exists():
        raise ValidationError('Return handover has already been recorded for this booking.')

    handover = WebHandover.objects.create(
        booking=booking,
        staff=staff,
        handover_type=WebHandover.HandoverType.RETURN,
        handover_datetime=handover_datetime or timezone.now(),
        mileage=mileage,
        fuel_level=fuel_level,
        vehicle_condition=vehicle_condition,
        damages_reported=damages_reported or '',
        additional_charges=additional_charges or Decimal('0.00'),
        inspection_image=inspection_image,
        is_confirmed=True,
    )

    booking.status = WebBooking.Status.COMPLETED
    booking.save(update_fields=['status', 'updated_at'])

    car = WebCar.objects.select_for_update().get(pk=booking.car_id)
    car.mileage = mileage
    car.hub = booking.dropoff_hub
    car.status = WebCar.Status.MAINTENANCE if mark_maintenance else WebCar.Status.AVAILABLE
    car.save(update_fields=['mileage', 'hub', 'status', 'updated_at'])

    Notification.objects.create(
        user=booking.customer,
        title=f'Vehicle Returned ({booking.booking_reference})',
        message=(
            f'Thank you for returning {car.year} {car.make} {car.model} to {booking.dropoff_hub.name}. '
            f'Additional charges: {handover.additional_charges}.'
        ),
        category=Notification.Category.HANDOVER,
        related_booking=booking,
    )
    return handover
