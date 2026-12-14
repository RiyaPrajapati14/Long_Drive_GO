import math
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.cars.models import WebCar
from apps.hubs.models import WebHub
from apps.users.models import Notification
from .models import WebBooking

CONFLICTING_BOOKING_STATUSES = (
    WebBooking.Status.PENDING,
    WebBooking.Status.APPROVED,
    WebBooking.Status.ACTIVE,
)


def ensure_aware(dt):
    """Normalize naive datetimes to the active Django timezone."""
    if dt is not None and timezone.is_naive(dt):
        return timezone.make_aware(dt, timezone.get_current_timezone())
    return dt


def calculate_rental_pricing(car, pickup_datetime, return_datetime):
    """Calculate rental duration in whole days (rounded up) and total price."""
    pickup_datetime = ensure_aware(pickup_datetime)
    return_datetime = ensure_aware(return_datetime)
    if not pickup_datetime or not return_datetime:
        raise ValidationError('Both pickup and return date/time are required.')
    if return_datetime <= pickup_datetime:
        raise ValidationError('Return date and time must be after pickup date and time.')

    seconds = (return_datetime - pickup_datetime).total_seconds()
    total_days = max(1, math.ceil(seconds / 86400))
    total_price = (Decimal(total_days) * car.daily_rate).quantize(Decimal('0.01'))
    return total_days, total_price


def get_overlapping_bookings(car, pickup_datetime, return_datetime, exclude_booking_id=None):
    """Return queryset of active/pending/approved bookings overlapping the requested window."""
    qs = WebBooking.objects.filter(
        car=car,
        status__in=CONFLICTING_BOOKING_STATUSES,
        pickup_datetime__lt=return_datetime,
        return_datetime__gt=pickup_datetime,
    )
    if exclude_booking_id:
        qs = qs.exclude(pk=exclude_booking_id)
    return qs


def check_car_availability(car, pickup_datetime, return_datetime):
    """Check whether a car is active, available, and conflict-free for the requested dates."""
    pickup_datetime = ensure_aware(pickup_datetime)
    return_datetime = ensure_aware(return_datetime)

    if not car.is_active or car.status in (WebCar.Status.MAINTENANCE, WebCar.Status.INACTIVE):
        return False, 'This vehicle is currently unavailable for rental.'

    if pickup_datetime < timezone.now() - timezone.timedelta(minutes=5):
        return False, 'Pickup date and time cannot be in the past.'

    if return_datetime <= pickup_datetime:
        return False, 'Return date and time must be after pickup date and time.'

    if get_overlapping_bookings(car, pickup_datetime, return_datetime).exists():
        return False, 'This vehicle is already reserved during the selected dates.'

    return True, 'Vehicle is available for the selected dates.'


@transaction.atomic
def create_booking(
    *,
    customer,
    car_id,
    pickup_hub_id,
    dropoff_hub_id,
    pickup_datetime,
    return_datetime,
    customer_notes='',
):
    """Create a transaction-safe booking with row-level lock on the vehicle."""
    pickup_datetime = ensure_aware(pickup_datetime)
    return_datetime = ensure_aware(return_datetime)

    car = WebCar.objects.select_for_update().select_related('hub').filter(pk=car_id).first()
    if not car:
        raise ValidationError('Selected vehicle was not found.')

    pickup_hub = WebHub.objects.filter(pk=pickup_hub_id, is_active=True).first()
    if not pickup_hub:
        raise ValidationError('Selected pickup hub is not active or does not exist.')

    dropoff_hub = WebHub.objects.filter(pk=dropoff_hub_id, is_active=True).first()
    if not dropoff_hub:
        raise ValidationError('Selected drop-off hub is not active or does not exist.')

    available, reason = check_car_availability(car, pickup_datetime, return_datetime)
    if not available:
        raise ValidationError(reason)

    total_days, total_price = calculate_rental_pricing(car, pickup_datetime, return_datetime)

    booking = WebBooking.objects.create(
        customer=customer,
        car=car,
        pickup_hub=pickup_hub,
        dropoff_hub=dropoff_hub,
        pickup_datetime=pickup_datetime,
        return_datetime=return_datetime,
        total_days=total_days,
        daily_rate=car.daily_rate,
        total_price=total_price,
        status=WebBooking.Status.PENDING,
        customer_notes=customer_notes or '',
    )

    Notification.objects.create(
        user=customer,
        title=f'Booking {booking.booking_reference} Submitted',
        message=(
            f'Your reservation for {car.year} {car.make} {car.model} '
            f'from {pickup_hub.name} is pending review.'
        ),
        category=Notification.Category.BOOKING,
        related_booking=booking,
    )
    return booking


@transaction.atomic
def cancel_booking(booking, actor, reason=''):
    """Cancel an eligible pending or approved booking."""
    booking = WebBooking.objects.select_for_update().get(pk=booking.pk)
    if booking.status not in (WebBooking.Status.PENDING, WebBooking.Status.APPROVED):
        raise ValidationError('Only pending or approved bookings can be cancelled.')

    booking.status = WebBooking.Status.CANCELLED
    booking.cancellation_reason = reason or 'Cancelled by user.'
    booking.cancelled_at = timezone.now()
    booking.save(update_fields=['status', 'cancellation_reason', 'cancelled_at', 'updated_at'])

    Notification.objects.create(
        user=booking.customer,
        title=f'Booking {booking.booking_reference} Cancelled',
        message=f'Booking {booking.booking_reference} has been cancelled.',
        category=Notification.Category.BOOKING,
        related_booking=booking,
    )
    return booking


@transaction.atomic
def review_booking(booking, reviewer, approve, reason=''):
    """Approve or reject a pending booking."""
    booking = WebBooking.objects.select_for_update().select_related('car').get(pk=booking.pk)
    if booking.status != WebBooking.Status.PENDING:
        raise ValidationError('Only pending bookings can be approved or rejected.')

    if approve:
        if get_overlapping_bookings(
            booking.car,
            booking.pickup_datetime,
            booking.return_datetime,
            exclude_booking_id=booking.pk,
        ).exists():
            raise ValidationError('Cannot approve: another booking overlaps these dates.')
        booking.status = WebBooking.Status.APPROVED
        title = f'Booking {booking.booking_reference} Approved'
        msg = f'Your reservation for {booking.car.make} {booking.car.model} is approved for pickup.'
    else:
        booking.status = WebBooking.Status.REJECTED
        booking.cancellation_reason = reason or 'Rejected by administrator.'
        title = f'Booking {booking.booking_reference} Rejected'
        msg = f'Your reservation {booking.booking_reference} was rejected. {booking.cancellation_reason}'

    booking.reviewed_by = reviewer
    booking.save(update_fields=['status', 'reviewed_by', 'cancellation_reason', 'updated_at'])

    Notification.objects.create(
        user=booking.customer,
        title=title,
        message=msg,
        category=Notification.Category.BOOKING,
        related_booking=booking,
    )
    return booking
