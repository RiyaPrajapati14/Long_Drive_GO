from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_datetime
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.services import (
    CONFLICTING_BOOKING_STATUSES,
    calculate_rental_pricing,
    check_car_availability,
    ensure_aware,
)
from apps.bookings.models import WebBooking
from apps.users.permissions import IsAdminRole, get_effective_role
from .models import WebCar
from .serializers import WebCarSerializer


class CarListCreateAPIView(generics.ListCreateAPIView):
    """List vehicles with search/availability filters or create a vehicle (admin)."""

    serializer_class = WebCarSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAdminRole()]

    def get_queryset(self):
        qs = WebCar.objects.select_related('hub').all()
        params = self.request.query_params

        include_inactive = params.get('include_inactive') == 'true'
        if not (include_inactive and get_effective_role(self.request.user) in ('staff', 'admin')):
            qs = qs.filter(is_active=True, hub__is_active=True)

        hub_id = params.get('hub')
        category = params.get('category')
        transmission = params.get('transmission')
        fuel_type = params.get('fuel_type')
        car_status = params.get('status')
        min_price = params.get('min_price')
        max_price = params.get('max_price')
        seats = params.get('seats')
        q = params.get('q')
        pickup_str = params.get('pickup_datetime')
        return_str = params.get('return_datetime')

        if hub_id:
            qs = qs.filter(hub_id=hub_id)
        if category:
            qs = qs.filter(category=category)
        if transmission:
            qs = qs.filter(transmission=transmission)
        if fuel_type:
            qs = qs.filter(fuel_type=fuel_type)
        if car_status:
            qs = qs.filter(status=car_status)
        if min_price:
            qs = qs.filter(daily_rate__gte=min_price)
        if max_price:
            qs = qs.filter(daily_rate__lte=max_price)
        if seats:
            qs = qs.filter(seating_capacity__gte=seats)
        if q:
            qs = qs.filter(
                Q(make__icontains=q)
                | Q(model__icontains=q)
                | Q(registration_number__icontains=q)
                | Q(hub__city__icontains=q)
                | Q(hub__name__icontains=q)
            )

        if pickup_str and return_str:
            pickup_dt = ensure_aware(parse_datetime(pickup_str))
            return_dt = ensure_aware(parse_datetime(return_str))
            if pickup_dt and return_dt and return_dt > pickup_dt:
                conflicting_car_ids = WebBooking.objects.filter(
                    status__in=CONFLICTING_BOOKING_STATUSES,
                    pickup_datetime__lt=return_dt,
                    return_datetime__gt=pickup_dt,
                ).values_list('car_id', flat=True)
                qs = qs.filter(status=WebCar.Status.AVAILABLE).exclude(id__in=conflicting_car_ids)

        return qs


class CarDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve a car (public) or update/deactivate a car (admin)."""

    queryset = WebCar.objects.select_related('hub').all()
    serializer_class = WebCarSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAdminRole()]

    def destroy(self, request, *args, **kwargs):
        car = self.get_object()
        try:
            car.delete()
            return Response({'message': 'Vehicle deleted successfully.'}, status=status.HTTP_200_OK)
        except ProtectedError:
            car.is_active = False
            car.status = WebCar.Status.INACTIVE
            car.save(update_fields=['is_active', 'status'])
            return Response(
                {'message': 'Vehicle has existing bookings and was deactivated instead.'},
                status=status.HTTP_200_OK,
            )


class CarAvailabilityAPIView(APIView):
    """Check vehicle availability and calculate rental pricing for a date window."""

    permission_classes = [AllowAny]

    def get(self, request, pk):
        car = get_object_or_404(WebCar.objects.select_related('hub'), pk=pk)
        pickup_str = request.query_params.get('pickup_datetime')
        return_str = request.query_params.get('return_datetime')

        if not pickup_str or not return_str:
            return Response(
                {'detail': 'pickup_datetime and return_datetime query parameters are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        pickup_dt = ensure_aware(parse_datetime(pickup_str))
        return_dt = ensure_aware(parse_datetime(return_str))
        if not pickup_dt or not return_dt:
            return Response(
                {'detail': 'Invalid ISO datetime format for pickup_datetime or return_datetime.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        available, reason = check_car_availability(car, pickup_dt, return_dt)
        payload = {
            'car_id': car.id,
            'available': available,
            'reason': reason,
            'daily_rate': str(car.daily_rate),
            'security_deposit': str(car.security_deposit),
        }
        try:
            total_days, total_price = calculate_rental_pricing(car, pickup_dt, return_dt)
            payload['total_days'] = total_days
            payload['estimated_total'] = str(total_price)
        except DjangoValidationError:
            payload['total_days'] = 0
            payload['estimated_total'] = '0.00'

        return Response(payload, status=status.HTTP_200_OK)
