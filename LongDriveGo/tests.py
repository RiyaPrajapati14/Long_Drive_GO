from datetime import timedelta
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.bookings.models import WebBooking
from apps.cars.models import WebCar
from apps.handovers.models import WebHandover
from apps.hubs.models import WebHub
from apps.users.models import User


class Week1HealthAndTemplateTests(TestCase):
    """Verify Week 1 health endpoint and base template rendering."""

    def test_health_endpoint_returns_200_and_expected_payload(self):
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                'status': 'ok',
                'message': 'LongDriveGo API is running',
            },
        )

    def test_home_renders_base_template_with_header_footer_and_tailwind(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'LongDriveGo')
        self.assertContains(response, '/static/css/output.css')
        self.assertContains(response, '/static/js/main.js')
        self.assertContains(response, 'mobile-menu-toggle')
        self.assertContains(response, 'Week 1 Foundation Active')


class Week1DatabaseSchemaTests(TestCase):
    """Verify the five core database models, relationships, and constraints."""

    def setUp(self):
        self.hub_pickup = WebHub.objects.create(
            name='Bengaluru Central Hub',
            code='LDG-BLR-01',
            address_line1='100 MG Road',
            city='Bengaluru',
            state='Karnataka',
            postal_code='560001',
            phone_number='+919900000001',
        )
        self.hub_dropoff = WebHub.objects.create(
            name='Bengaluru Airport Hub',
            code='LDG-BLR-02',
            address_line1='Terminal 1 Access Rd',
            city='Bengaluru',
            state='Karnataka',
            postal_code='560300',
            phone_number='+919900000002',
        )
        self.customer = User.objects.create_user(
            username='cust1',
            email='cust1@example.com',
            password='StrongPassword123!',
            role=User.Role.CUSTOMER,
        )
        self.staff = User.objects.create_user(
            username='staff1',
            email='staff1@example.com',
            password='StrongPassword123!',
            role=User.Role.STAFF,
            assigned_hub=self.hub_pickup,
        )
        self.car = WebCar.objects.create(
            hub=self.hub_pickup,
            make='Toyota',
            model='Innova Hycross',
            year=2025,
            registration_number='KA01AB1234',
            daily_rate=Decimal('3200.00'),
        )

    def test_booking_and_handover_relationships(self):
        now = timezone.now()
        booking = WebBooking.objects.create(
            customer=self.customer,
            car=self.car,
            pickup_hub=self.hub_pickup,
            dropoff_hub=self.hub_dropoff,
            pickup_datetime=now + timedelta(days=1),
            return_datetime=now + timedelta(days=3),
            total_days=2,
            daily_rate=self.car.daily_rate,
            total_price=Decimal('6400.00'),
        )
        self.assertTrue(booking.booking_reference.startswith('LDG-'))

        pickup = WebHandover.objects.create(
            booking=booking,
            staff=self.staff,
            handover_type=WebHandover.HandoverType.PICKUP,
            handover_datetime=now + timedelta(days=1),
            mileage=15000,
            fuel_level=90,
            vehicle_condition='Clean exterior and interior.',
        )
        self.assertEqual(pickup.booking, booking)
        self.assertEqual(self.staff.assigned_hub, self.hub_pickup)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                WebHandover.objects.create(
                    booking=booking,
                    staff=self.staff,
                    handover_type=WebHandover.HandoverType.PICKUP,
                    handover_datetime=now + timedelta(days=1),
                    mileage=15010,
                    fuel_level=90,
                    vehicle_condition='Duplicate pickup must fail.',
                )

    def test_booking_return_must_be_after_pickup(self):
        now = timezone.now()
        invalid_booking = WebBooking(
            customer=self.customer,
            car=self.car,
            pickup_hub=self.hub_pickup,
            dropoff_hub=self.hub_dropoff,
            pickup_datetime=now + timedelta(days=3),
            return_datetime=now + timedelta(days=1),
            total_days=1,
            daily_rate=self.car.daily_rate,
            total_price=Decimal('3200.00'),
        )
        with self.assertRaises(ValidationError):
            invalid_booking.full_clean()
