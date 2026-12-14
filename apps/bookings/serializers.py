from rest_framework import serializers

from apps.handovers.models import WebHandover
from .models import WebBooking


class BookingHandoverSummarySerializer(serializers.ModelSerializer):
    """Lightweight summary of pickup/return handovers embedded in booking responses."""

    staff_username = serializers.CharField(source='staff.username', read_only=True)
    inspection_image_url = serializers.SerializerMethodField()

    class Meta:
        model = WebHandover
        fields = (
            'id',
            'handover_type',
            'staff_username',
            'handover_datetime',
            'mileage',
            'fuel_level',
            'vehicle_condition',
            'damages_reported',
            'additional_charges',
            'inspection_image_url',
            'is_confirmed',
        )

    def get_inspection_image_url(self, obj):
        if obj.inspection_image:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.inspection_image.url) if request else obj.inspection_image.url
        return None


class WebBookingSerializer(serializers.ModelSerializer):
    """Serializer for reading bookings with related vehicle, hub, and customer details."""

    customer_username = serializers.CharField(source='customer.username', read_only=True)
    customer_email = serializers.EmailField(source='customer.email', read_only=True)
    customer_name = serializers.SerializerMethodField()
    customer_phone = serializers.CharField(source='customer.phone_number', read_only=True)
    car_label = serializers.SerializerMethodField()
    car_registration = serializers.CharField(source='car.registration_number', read_only=True)
    car_mileage = serializers.IntegerField(source='car.mileage', read_only=True)
    car_image_url = serializers.SerializerMethodField()
    pickup_hub_name = serializers.CharField(source='pickup_hub.name', read_only=True)
    dropoff_hub_name = serializers.CharField(source='dropoff_hub.name', read_only=True)
    reviewed_by_username = serializers.CharField(source='reviewed_by.username', read_only=True)
    handovers = BookingHandoverSummarySerializer(many=True, read_only=True)

    class Meta:
        model = WebBooking
        fields = (
            'id',
            'booking_reference',
            'customer',
            'customer_username',
            'customer_email',
            'customer_name',
            'customer_phone',
            'car',
            'car_label',
            'car_registration',
            'car_mileage',
            'car_image_url',
            'pickup_hub',
            'pickup_hub_name',
            'dropoff_hub',
            'dropoff_hub_name',
            'pickup_datetime',
            'return_datetime',
            'total_days',
            'daily_rate',
            'total_price',
            'status',
            'reviewed_by',
            'reviewed_by_username',
            'cancellation_reason',
            'cancelled_at',
            'customer_notes',
            'handovers',
            'created_at',
            'updated_at',
        )
        read_only_fields = fields

    def get_customer_name(self, obj):
        full = f'{obj.customer.first_name} {obj.customer.last_name}'.strip()
        return full or obj.customer.username

    def get_car_label(self, obj):
        return f'{obj.car.year} {obj.car.make} {obj.car.model}'

    def get_car_image_url(self, obj):
        if obj.car.image:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.car.image.url) if request else obj.car.image.url
        return None


class BookingCreateSerializer(serializers.Serializer):
    """Input serializer for creating a new vehicle reservation."""

    car = serializers.IntegerField()
    pickup_hub = serializers.IntegerField()
    dropoff_hub = serializers.IntegerField()
    pickup_datetime = serializers.DateTimeField()
    return_datetime = serializers.DateTimeField()
    customer_notes = serializers.CharField(required=False, allow_blank=True, default='')


class BookingActionSerializer(serializers.Serializer):
    """Optional reason payload for booking cancellation or rejection."""

    reason = serializers.CharField(required=False, allow_blank=True, default='')
