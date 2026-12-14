from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Notification, SystemSetting, User
from .permissions import get_effective_role


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for viewing and updating the authenticated user's profile."""

    effective_role = serializers.SerializerMethodField()
    assigned_hub_name = serializers.CharField(source='assigned_hub.name', read_only=True)

    class Meta:
        model = User
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'role',
            'effective_role',
            'phone_number',
            'address',
            'driver_license_number',
            'assigned_hub',
            'assigned_hub_name',
            'profile_image',
            'is_active',
            'date_joined',
            'created_at',
        )
        read_only_fields = ('id', 'username', 'role', 'assigned_hub', 'is_active', 'date_joined', 'created_at')

    def get_effective_role(self, obj):
        return get_effective_role(obj)

    def validate_email(self, value):
        normalized = value.strip().lower()
        qs = User.objects.filter(email=normalized)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return normalized

    def validate_driver_license_number(self, value):
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        qs = User.objects.filter(driver_license_number=cleaned)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('This driver license number is already registered.')
        return cleaned


class RegisterSerializer(serializers.ModelSerializer):
    """Serializer for public customer registration."""

    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = (
            'username',
            'email',
            'first_name',
            'last_name',
            'phone_number',
            'address',
            'driver_license_number',
            'password',
            'confirm_password',
        )

    def validate_email(self, value):
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError('An account with this email already exists.')
        return normalized

    def validate_driver_license_number(self, value):
        if not value or not value.strip():
            return None
        cleaned = value.strip()
        if User.objects.filter(driver_license_number=cleaned).exists():
            raise serializers.ValidationError('This driver license number is already registered.')
        return cleaned

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        validate_password(attrs['password'])
        return attrs

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        password = validated_data.pop('password')
        user = User(role=User.Role.CUSTOMER, **validated_data)
        user.set_password(password)
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    """Serializer supporting login via username or email."""

    identifier = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        identifier = attrs['identifier'].strip()
        password = attrs['password']

        username = identifier
        if '@' in identifier:
            matched = User.objects.filter(email=identifier.lower()).first()
            if matched:
                username = matched.username

        user = authenticate(username=username, password=password)
        if not user:
            raise serializers.ValidationError('Invalid credentials. Please check your username/email and password.')
        if not user.is_active:
            raise serializers.ValidationError('This account has been deactivated.')
        attrs['user'] = user
        return attrs


class PasswordChangeSerializer(serializers.Serializer):
    """Serializer for changing password of the authenticated user."""

    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True)

    def validate_current_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value

    def validate(self, attrs):
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'New passwords do not match.'})
        validate_password(attrs['new_password'], self.context['request'].user)
        return attrs


class PasswordResetRequestSerializer(serializers.Serializer):
    """Serializer to request a password reset token."""

    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Serializer to confirm password reset with uid and token."""

    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        validate_password(attrs['new_password'])
        return attrs


class AdminUserSerializer(serializers.ModelSerializer):
    """Serializer for administrators managing customer, staff, and admin accounts."""

    password = serializers.CharField(write_only=True, required=False, min_length=8)
    assigned_hub_name = serializers.CharField(source='assigned_hub.name', read_only=True)

    class Meta:
        model = User
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'role',
            'phone_number',
            'address',
            'driver_license_number',
            'assigned_hub',
            'assigned_hub_name',
            'is_active',
            'password',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('id', 'created_at', 'updated_at')

    def validate_email(self, value):
        normalized = value.strip().lower()
        qs = User.objects.filter(email=normalized)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Email is already in use.')
        return normalized

    def validate_driver_license_number(self, value):
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        qs = User.objects.filter(driver_license_number=cleaned)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Driver license number is already in use.')
        return cleaned

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        if not password:
            raise serializers.ValidationError({'password': 'Password is required when creating a user.'})
        validate_password(password)
        user = User(**validated_data)
        user.is_staff = user.role in (User.Role.STAFF, User.Role.ADMIN)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        if 'role' in validated_data:
            instance.is_staff = instance.role in (User.Role.STAFF, User.Role.ADMIN)
        if password:
            validate_password(password, instance)
            instance.set_password(password)
        instance.save()
        return instance


class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for user notifications."""

    booking_reference = serializers.CharField(
        source='related_booking.booking_reference',
        read_only=True,
    )

    class Meta:
        model = Notification
        fields = (
            'id',
            'title',
            'message',
            'category',
            'related_booking',
            'booking_reference',
            'is_read',
            'created_at',
        )
        read_only_fields = fields


class SystemSettingSerializer(serializers.ModelSerializer):
    """Serializer for platform-wide LongDriveGo configuration."""

    class Meta:
        model = SystemSetting
        fields = (
            'company_name',
            'support_email',
            'support_phone',
            'currency_symbol',
            'cancellation_cutoff_hours',
            'maintenance_mode',
            'updated_at',
        )
        read_only_fields = ('updated_at',)
