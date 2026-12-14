import json
from rest_framework import serializers

from .models import WebCar


class WebCarSerializer(serializers.ModelSerializer):
    """Serializer for vehicle fleet records with hub metadata."""

    hub_name = serializers.CharField(source='hub.name', read_only=True)
    hub_code = serializers.CharField(source='hub.code', read_only=True)
    hub_city = serializers.CharField(source='hub.city', read_only=True)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = WebCar
        fields = (
            'id',
            'hub',
            'hub_name',
            'hub_code',
            'hub_city',
            'make',
            'model',
            'year',
            'registration_number',
            'vin',
            'category',
            'transmission',
            'fuel_type',
            'seating_capacity',
            'color',
            'mileage',
            'daily_rate',
            'security_deposit',
            'image',
            'image_url',
            'description',
            'specifications',
            'status',
            'is_active',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None

    def validate_registration_number(self, value):
        return value.strip().upper()

    def validate_vin(self, value):
        if value is None:
            return None
        cleaned = value.strip().upper()
        return cleaned or None

    def validate_specifications(self, value):
        if isinstance(value, str):
            cleaned = value.strip()
            if not cleaned:
                return {}
            try:
                parsed = json.loads(cleaned)
                if not isinstance(parsed, dict):
                    raise serializers.ValidationError('Specifications must be a JSON object.')
                return parsed
            except json.JSONDecodeError as exc:
                raise serializers.ValidationError(f'Invalid JSON specifications: {exc}')
        return value or {}
