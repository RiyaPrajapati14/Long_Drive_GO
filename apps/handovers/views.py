import csv
from decimal import Decimal
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.models import WebBooking
from apps.bookings.serializers import WebBookingSerializer
from apps.cars.models import WebCar
from apps.hubs.models import WebHub
from apps.users.models import User
from apps.users.permissions import IsAdminRole, IsStaffOrAdminRole, get_effective_role
from .models import WebHandover
from .serializers import (
    PickupHandoverInputSerializer,
    ReturnHandoverInputSerializer,
    WebHandoverSerializer,
)
from .services import record_pickup_handover, record_return_handover


class HandoverListAPIView(generics.ListAPIView):
    """List handover inspection records for staff/admin, or customer's own bookings."""

    serializer_class = WebHandoverSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = WebHandover.objects.select_related('booking__car', 'booking__customer', 'staff')
        if get_effective_role(self.request.user) not in ('staff', 'admin'):
            qs = qs.filter(booking__customer=self.request.user)
        handover_type = self.request.query_params.get('handover_type')
        booking_id = self.request.query_params.get('booking')
        if handover_type:
            qs = qs.filter(handover_type=handover_type)
        if booking_id:
            qs = qs.filter(booking_id=booking_id)
        return qs


class PickupHandoverAPIView(APIView):
    """Staff/Admin endpoint to confirm vehicle pickup and record initial inspection."""

    permission_classes = [IsStaffOrAdminRole]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def post(self, request):
        serializer = PickupHandoverInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            handover = record_pickup_handover(
                booking_id=data['booking'],
                staff=request.user,
                mileage=data['mileage'],
                fuel_level=data['fuel_level'],
                vehicle_condition=data['vehicle_condition'],
                handover_datetime=data.get('handover_datetime'),
                damages_reported=data.get('damages_reported', ''),
                inspection_image=data.get('inspection_image'),
            )
        except DjangoValidationError as exc:
            detail = exc.messages[0] if hasattr(exc, 'messages') else str(exc)
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            WebHandoverSerializer(handover, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class ReturnHandoverAPIView(APIView):
    """Staff/Admin endpoint to inspect returned vehicle and complete booking."""

    permission_classes = [IsStaffOrAdminRole]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def post(self, request):
        serializer = ReturnHandoverInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            handover = record_return_handover(
                booking_id=data['booking'],
                staff=request.user,
                mileage=data['mileage'],
                fuel_level=data['fuel_level'],
                vehicle_condition=data['vehicle_condition'],
                handover_datetime=data.get('handover_datetime'),
                damages_reported=data.get('damages_reported', ''),
                additional_charges=data.get('additional_charges', Decimal('0.00')),
                inspection_image=data.get('inspection_image'),
                mark_maintenance=data.get('mark_maintenance', False),
            )
        except DjangoValidationError as exc:
            detail = exc.messages[0] if hasattr(exc, 'messages') else str(exc)
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            WebHandoverSerializer(handover, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class StaffDashboardAPIView(APIView):
    """Return assigned hub operational overview: upcoming pickups, active rentals, pending returns."""

    permission_classes = [IsStaffOrAdminRole]

    def get(self, request):
        base_bookings = WebBooking.objects.select_related(
            'customer',
            'car',
            'pickup_hub',
            'dropoff_hub',
            'reviewed_by',
        ).prefetch_related('handovers__staff')

        hub_filter = request.query_params.get('hub')
        if not hub_filter and request.user.assigned_hub_id and get_effective_role(request.user) == 'staff':
            hub_filter = str(request.user.assigned_hub_id)

        upcoming_qs = base_bookings.filter(status=WebBooking.Status.APPROVED)
        active_qs = base_bookings.filter(status=WebBooking.Status.ACTIVE)
        pending_approval_qs = base_bookings.filter(status=WebBooking.Status.PENDING)

        if hub_filter:
            upcoming_qs = upcoming_qs.filter(pickup_hub_id=hub_filter)
            active_qs = active_qs.filter(Q(pickup_hub_id=hub_filter) | Q(dropoff_hub_id=hub_filter))
            pending_approval_qs = pending_approval_qs.filter(pickup_hub_id=hub_filter)

        recent_handovers = WebHandover.objects.select_related(
            'booking__car',
            'booking__customer',
            'staff',
        )[:10]

        return Response(
            {
                'assigned_hub': request.user.assigned_hub.name if request.user.assigned_hub else 'All Hubs',
                'counts': {
                    'pending_verification': pending_approval_qs.count(),
                    'upcoming_pickups': upcoming_qs.count(),
                    'active_rentals': active_qs.count(),
                    'total_handovers_today': WebHandover.objects.count(),
                },
                'pending_verification': WebBookingSerializer(
                    pending_approval_qs[:20],
                    many=True,
                    context={'request': request},
                ).data,
                'upcoming_pickups': WebBookingSerializer(
                    upcoming_qs.order_by('pickup_datetime')[:20],
                    many=True,
                    context={'request': request},
                ).data,
                'active_rentals': WebBookingSerializer(
                    active_qs.order_by('return_datetime')[:20],
                    many=True,
                    context={'request': request},
                ).data,
                'recent_handovers': WebHandoverSerializer(
                    recent_handovers,
                    many=True,
                    context={'request': request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminDashboardAPIView(APIView):
    """Return centralized business KPIs and analytical breakdowns for Web Admin."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        user_stats = User.objects.aggregate(
            total_users=Count('id'),
            total_customers=Count('id', filter=Q(role=User.Role.CUSTOMER)),
            total_staff=Count('id', filter=Q(role=User.Role.STAFF)),
            total_admins=Count('id', filter=Q(role=User.Role.ADMIN)),
        )
        car_stats = WebCar.objects.aggregate(
            total_vehicles=Count('id'),
            available_vehicles=Count('id', filter=Q(is_active=True, status=WebCar.Status.AVAILABLE)),
            rented_vehicles=Count('id', filter=Q(status=WebCar.Status.RENTED)),
            maintenance_vehicles=Count('id', filter=Q(status=WebCar.Status.MAINTENANCE)),
        )
        booking_stats = WebBooking.objects.aggregate(
            total_bookings=Count('id'),
            pending_bookings=Count('id', filter=Q(status=WebBooking.Status.PENDING)),
            approved_bookings=Count('id', filter=Q(status=WebBooking.Status.APPROVED)),
            active_rentals=Count('id', filter=Q(status=WebBooking.Status.ACTIVE)),
            completed_bookings=Count('id', filter=Q(status=WebBooking.Status.COMPLETED)),
            cancelled_bookings=Count('id', filter=Q(status=WebBooking.Status.CANCELLED)),
            rental_revenue=Sum(
                'total_price',
                filter=Q(status__in=[WebBooking.Status.ACTIVE, WebBooking.Status.COMPLETED]),
            ),
        )
        extra_charges = WebHandover.objects.aggregate(total_charges=Sum('additional_charges'))

        rental_rev = booking_stats['rental_revenue'] or Decimal('0.00')
        charges_rev = extra_charges['total_charges'] or Decimal('0.00')
        total_revenue = (rental_rev + charges_rev).quantize(Decimal('0.01'))

        hub_breakdown = list(
            WebHub.objects.annotate(
                cars_count=Count('cars', distinct=True),
                pickups_count=Count('pickup_bookings', distinct=True),
            ).values('id', 'name', 'code', 'city', 'is_active', 'cars_count', 'pickups_count')
        )

        category_breakdown = list(
            WebCar.objects.values('category').annotate(
                total=Count('id'),
                available=Count('id', filter=Q(status=WebCar.Status.AVAILABLE, is_active=True)),
            ).order_by('category')
        )

        recent_bookings = WebBooking.objects.select_related(
            'customer',
            'car',
            'pickup_hub',
            'dropoff_hub',
            'reviewed_by',
        ).prefetch_related('handovers__staff')[:10]

        return Response(
            {
                'kpis': {
                    **user_stats,
                    **car_stats,
                    'total_hubs': WebHub.objects.count(),
                    'active_hubs': WebHub.objects.filter(is_active=True).count(),
                    'total_bookings': booking_stats['total_bookings'],
                    'pending_bookings': booking_stats['pending_bookings'],
                    'approved_bookings': booking_stats['approved_bookings'],
                    'active_rentals': booking_stats['active_rentals'],
                    'completed_bookings': booking_stats['completed_bookings'],
                    'cancelled_bookings': booking_stats['cancelled_bookings'],
                    'total_handovers': WebHandover.objects.count(),
                    'rental_revenue': str(rental_rev),
                    'additional_charges_revenue': str(charges_rev),
                    'total_revenue': str(total_revenue),
                },
                'hub_breakdown': hub_breakdown,
                'category_breakdown': category_breakdown,
                'recent_bookings': WebBookingSerializer(
                    recent_bookings,
                    many=True,
                    context={'request': request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminBookingsExportCSVAPIView(APIView):
    """Export all bookings and handover charges as a CSV report (admin only)."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="longdrivego_bookings_report.csv"'
        writer = csv.writer(response)
        writer.writerow([
            'Booking Reference',
            'Customer',
            'Vehicle',
            'Registration',
            'Pickup Hub',
            'Dropoff Hub',
            'Pickup DateTime',
            'Return DateTime',
            'Days',
            'Rental Total',
            'Status',
        ])
        bookings = WebBooking.objects.select_related('customer', 'car', 'pickup_hub', 'dropoff_hub').all()
        for b in bookings:
            writer.writerow([
                b.booking_reference,
                b.customer.username,
                f'{b.car.year} {b.car.make} {b.car.model}',
                b.car.registration_number,
                b.pickup_hub.name,
                b.dropoff_hub.name,
                b.pickup_datetime.isoformat(),
                b.return_datetime.isoformat(),
                b.total_days,
                str(b.total_price),
                b.status,
            ])
        return response
