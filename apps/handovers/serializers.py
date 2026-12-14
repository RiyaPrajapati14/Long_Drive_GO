from decimal import Decimal
from rest_framework import serializers

from .models import WebHandover


class WebHandoverSerializer(serializers.ModelSerializer):
    """Serializer for reading vehicle pickup and return handover records."""

    booking_reference = serializers.CharField(source='booking.booking_reference', read_only=True)
    customer_username = serializers.CharField(source='booking.customer.username', read_only=True)
    car_label = serializers.SerializerMethodField()
    car_registration = serializers.CharField(source='booking.car.registration_number', read_only=True)
    staff_username = serializers.CharField(source='staff.username', read_only=True)
    inspection_image_url = serializers.SerializerMethodField()

    class Meta:
        model = WebHandover
        fields = (
            'id',
            'booking',
            'booking_reference',
            'customer_username',
            'car_label',
            'car_registration',
            'staff',
            'staff_username',
            'handover_type',
            'handover_datetime',
            'mileage',
            'fuel_level',
            'vehicle_condition',
            'damages_reported',
            'additional_charges',
            'inspection_image',
            'inspection_image_url',
            'is_confirmed',
            'created_at',
            'updated_at',
        )
        read_only_fields = fields

    def get_car_label(self, obj):
        car = obj.booking.car
        return f'{car.year} {car.make} {car.model}'

    def get_inspection_image_url(self, obj):
        if obj.inspection_image:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.inspection_image.url) if request else obj.inspection_image.url
        return None


class PickupHandoverInputSerializer(serializers.Serializer):
    """Input validation for recording a vehicle pickup handover."""

    booking = serializers.IntegerField()
    mileage = serializers.IntegerField(min_value=0)
    fuel_level = serializers.IntegerField(min_value=0, max_value=100)
    vehicle_condition = serializers.CharField()
    handover_datetime = serializers.DateTimeField(required=False)
    damages_reported = serializers.CharField(required=False, allow_blank=True, default='')
    inspection_image = serializers.ImageField(required=False, allow_null=True)


class ReturnHandoverInputSerializer(serializers.Serializer):
    """Input validation for recording a vehicle return inspection."""

    booking = serializers.IntegerField()
    mileage = serializers.IntegerField(min_value=0)
    fuel_level = serializers.IntegerField(min_value=0, max_value=100)
    vehicle_condition = serializers.CharField()
    handover_datetime = serializers.DateTimeField(required=False)
    damages_reported = serializers.CharField(required=False, allow_blank=True, default='')
    additional_charges = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.00'),
        required=False,
        default=Decimal('0.00'),
    )
    inspection_image = serializers.ImageField(required=False, allow_null=True)
    mark_maintenance = serializers.BooleanField(required=False, default=False)
