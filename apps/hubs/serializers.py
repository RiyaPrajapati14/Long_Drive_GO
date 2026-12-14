from rest_framework import serializers

from .models import WebHub


class WebHubSerializer(serializers.ModelSerializer):
    """Serializer for rental hub locations and active fleet counts."""

    active_cars_count = serializers.SerializerMethodField()
    total_cars_count = serializers.SerializerMethodField()

    class Meta:
        model = WebHub
        fields = (
            'id',
            'name',
            'code',
            'address_line1',
            'address_line2',
            'city',
            'state',
            'postal_code',
            'country',
            'phone_number',
            'email',
            'opening_time',
            'closing_time',
            'is_active',
            'active_cars_count',
            'total_cars_count',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_active_cars_count(self, obj):
        if hasattr(obj, '_active_cars_count'):
            return obj._active_cars_count
        return obj.cars.filter(is_active=True, status='available').count()

    def get_total_cars_count(self, obj):
        if hasattr(obj, '_total_cars_count'):
            return obj._total_cars_count
        return obj.cars.filter(is_active=True).count()

    def validate_code(self, value):
        return value.strip().upper()
