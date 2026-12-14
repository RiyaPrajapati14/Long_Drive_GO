from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.permissions import IsStaffOrAdminRole, get_effective_role
from .models import WebBooking
from .serializers import BookingActionSerializer, BookingCreateSerializer, WebBookingSerializer
from .services import cancel_booking, create_booking, review_booking


class BookingListCreateAPIView(generics.ListCreateAPIView):
    """List bookings (scoped by role) or submit a new reservation."""

    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return BookingCreateSerializer
        return WebBookingSerializer

    def get_queryset(self):
        qs = WebBooking.objects.select_related(
            'customer',
            'car',
            'pickup_hub',
            'dropoff_hub',
            'reviewed_by',
        ).prefetch_related('handovers__staff')

        role = get_effective_role(self.request.user)
        if role not in ('staff', 'admin'):
            qs = qs.filter(customer=self.request.user)

        params = self.request.query_params
        booking_status = params.get('status')
        pickup_hub = params.get('pickup_hub')
        car_id = params.get('car')
        q = params.get('q')

        if booking_status:
            qs = qs.filter(status=booking_status)
        if pickup_hub:
            qs = qs.filter(pickup_hub_id=pickup_hub)
        if car_id:
            qs = qs.filter(car_id=car_id)
        if q:
            qs = qs.filter(
                Q(booking_reference__icontains=q)
                | Q(customer__username__icontains=q)
                | Q(customer__email__icontains=q)
                | Q(car__make__icontains=q)
                | Q(car__model__icontains=q)
                | Q(car__registration_number__icontains=q)
            )
        return qs

    def create(self, request, *args, **kwargs):
        serializer = BookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            booking = create_booking(
                customer=request.user,
                car_id=data['car'],
                pickup_hub_id=data['pickup_hub'],
                dropoff_hub_id=data['dropoff_hub'],
                pickup_datetime=data['pickup_datetime'],
                return_datetime=data['return_datetime'],
                customer_notes=data.get('customer_notes', ''),
            )
        except DjangoValidationError as exc:
            detail = exc.messages[0] if hasattr(exc, 'messages') else str(exc)
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            WebBookingSerializer(booking, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class BookingDetailAPIView(generics.RetrieveAPIView):
    """Retrieve booking details for the booking owner, staff, or admin."""

    serializer_class = WebBookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = WebBooking.objects.select_related(
            'customer',
            'car',
            'pickup_hub',
            'dropoff_hub',
            'reviewed_by',
        ).prefetch_related('handovers__staff')
        if get_effective_role(self.request.user) in ('staff', 'admin'):
            return qs
        return qs.filter(customer=self.request.user)


class BookingCancelAPIView(APIView):
    """Allow booking owner or staff/admin to cancel an eligible reservation."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        booking = get_object_or_404(WebBooking, pk=pk)
        role = get_effective_role(request.user)
        if booking.customer != request.user and role not in ('staff', 'admin'):
            return Response({'detail': 'Not authorized to cancel this booking.'}, status=status.HTTP_403_FORBIDDEN)

        serializer = BookingActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            updated = cancel_booking(booking, request.user, serializer.validated_data.get('reason', ''))
        except DjangoValidationError as exc:
            detail = exc.messages[0] if hasattr(exc, 'messages') else str(exc)
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)

        return Response(WebBookingSerializer(updated, context={'request': request}).data, status=status.HTTP_200_OK)


class BookingApproveAPIView(APIView):
    """Approve a pending reservation (staff or admin)."""

    permission_classes = [IsStaffOrAdminRole]

    def post(self, request, pk):
        booking = get_object_or_404(WebBooking, pk=pk)
        try:
            updated = review_booking(booking, request.user, approve=True)
        except DjangoValidationError as exc:
            detail = exc.messages[0] if hasattr(exc, 'messages') else str(exc)
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)
        return Response(WebBookingSerializer(updated, context={'request': request}).data, status=status.HTTP_200_OK)


class BookingRejectAPIView(APIView):
    """Reject a pending reservation (staff or admin)."""

    permission_classes = [IsStaffOrAdminRole]

    def post(self, request, pk):
        booking = get_object_or_404(WebBooking, pk=pk)
        serializer = BookingActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            updated = review_booking(
                booking,
                request.user,
                approve=False,
                reason=serializer.validated_data.get('reason', ''),
            )
        except DjangoValidationError as exc:
            detail = exc.messages[0] if hasattr(exc, 'messages') else str(exc)
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)
        return Response(WebBookingSerializer(updated, context={'request': request}).data, status=status.HTTP_200_OK)


class BookingStatsAPIView(APIView):
    """Return booking statistics scoped to the authenticated user (or all for staff/admin)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = WebBooking.objects.all()
        if get_effective_role(request.user) not in ('staff', 'admin'):
            qs = qs.filter(customer=request.user)

        counts = qs.aggregate(
            total=Count('id'),
            pending=Count('id', filter=Q(status=WebBooking.Status.PENDING)),
            approved=Count('id', filter=Q(status=WebBooking.Status.APPROVED)),
            active=Count('id', filter=Q(status=WebBooking.Status.ACTIVE)),
            completed=Count('id', filter=Q(status=WebBooking.Status.COMPLETED)),
            cancelled=Count('id', filter=Q(status=WebBooking.Status.CANCELLED)),
            rejected=Count('id', filter=Q(status=WebBooking.Status.REJECTED)),
            total_spend=Sum('total_price', filter=Q(status__in=[WebBooking.Status.ACTIVE, WebBooking.Status.COMPLETED])),
        )
        counts['total_spend'] = str(counts['total_spend'] or '0.00')
        return Response(counts, status=status.HTTP_200_OK)
