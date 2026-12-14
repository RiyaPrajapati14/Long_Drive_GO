from datetime import timedelta
from decimal import Decimal
from urllib.parse import parse_qs, urlparse
from django.core import mail
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.bookings.models import WebBooking
from apps.cars.models import WebCar
from apps.handovers.models import WebHandover
from apps.hubs.models import WebHub
from apps.users.models import Notification, User


class Week1HealthAndTemplateTests(TestCase):
    """Verify Week 1 health endpoint, public routes, and Tailwind templates."""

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

    def test_public_pages_render_successfully(self):
        for route_name in ('home', 'public-about', 'public-cars', 'public-hubs', 'public-contact'):
            res = self.client.get(reverse(route_name))
            self.assertEqual(res.status_code, 200, f'{route_name} failed to render')
            self.assertContains(res, 'LongDriveGo')
            self.assertContains(res, '/static/css/output.css')
            self.assertContains(res, '<header')
            self.assertContains(res, '<footer')

        for auth_route in ('login', 'register', 'password-reset'):
            res = self.client.get(reverse(auth_route))
            self.assertEqual(res.status_code, 200, f'{auth_route} failed to render')
            self.assertContains(res, 'LongDriveGo')
            self.assertContains(res, '/static/css/output.css')
            self.assertNotContains(res, '<header')
            self.assertNotContains(res, '<footer')

    def test_contact_endpoint_validates_and_accepts_inquiry(self):
        res = self.client.post(
            '/api/contact',
            {
                'name': 'Riya Sharma',
                'email': 'riya@example.com',
                'subject': 'Corporate Fleet Inquiry',
                'message': 'Looking for monthly rental pricing for 5 sedans.',
            },
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn('message', res.json())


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


class EndToEndRentalWorkflowTests(TestCase):
    """Verify auth, RBAC, car/hub APIs, booking conflict rules, handovers, and admin analytics."""

    def setUp(self):
        self.api = APIClient()
        self.hub1 = WebHub.objects.create(
            name='Mumbai West Hub',
            code='LDG-BOM-01',
            address_line1='Link Road',
            city='Mumbai',
            state='Maharashtra',
            postal_code='400053',
            phone_number='+919800000001',
        )
        self.hub2 = WebHub.objects.create(
            name='Pune Central Hub',
            code='LDG-PNQ-01',
            address_line1='FC Road',
            city='Pune',
            state='Maharashtra',
            postal_code='411004',
            phone_number='+919800000002',
        )
        self.admin = User.objects.create_user(
            username='admin1',
            email='admin1@longdrivego.local',
            password='AdminPassword123!',
            role=User.Role.ADMIN,
            is_staff=True,
        )
        self.staff = User.objects.create_user(
            username='staff_bom',
            email='staff_bom@longdrivego.local',
            password='StaffPassword123!',
            role=User.Role.STAFF,
            is_staff=True,
            assigned_hub=self.hub1,
        )
        self.car = WebCar.objects.create(
            hub=self.hub1,
            make='Hyundai',
            model='Creta',
            year=2025,
            registration_number='MH02XY9001',
            category=WebCar.Category.SUV,
            transmission=WebCar.Transmission.AUTOMATIC,
            fuel_type=WebCar.FuelType.PETROL,
            seating_capacity=5,
            mileage=12000,
            daily_rate=Decimal('2500.00'),
            specifications={'ac': 'Automatic', 'carplay': 'Wireless'},
        )

    def test_auth_rbac_and_full_rental_lifecycle(self):
        # 1. Customer registers via API
        reg_res = self.api.post(
            '/api/auth/register',
            {
                'username': 'aarav',
                'email': 'aarav@example.com',
                'first_name': 'Aarav',
                'last_name': 'Patel',
                'phone_number': '9998887776',
                'password': 'CustomerPass123!',
                'confirm_password': 'CustomerPass123!',
            },
            format='json',
        )
        self.assertEqual(reg_res.status_code, 201)
        customer_token = reg_res.data['token']

        # Customer can access user panel HTML, blocked from staff/admin HTML & APIs
        self.assertEqual(self.api.get('/dashboard/').status_code, 200)
        self.assertEqual(self.api.get('/staff/').status_code, 403)
        self.assertEqual(self.api.get('/admin-panel/').status_code, 403)

        self.api.credentials(HTTP_AUTHORIZATION=f'Token {customer_token}')
        self.assertEqual(self.api.get('/api/admin/dashboard').status_code, 403)
        self.assertEqual(self.api.post('/api/hubs', {}, format='json').status_code, 403)

        # 2. Check availability & submit booking
        pickup_dt = (timezone.now() + timedelta(days=1)).replace(microsecond=0)
        return_dt = pickup_dt + timedelta(days=2)

        avail_res = self.api.get(
            f'/api/cars/{self.car.id}/availability',
            {'pickup_datetime': pickup_dt.isoformat(), 'return_datetime': return_dt.isoformat()},
        )
        self.assertEqual(avail_res.status_code, 200)
        self.assertTrue(avail_res.data['available'])
        self.assertEqual(avail_res.data['total_days'], 2)
        self.assertEqual(avail_res.data['estimated_total'], '5000.00')

        book_res = self.api.post(
            '/api/bookings',
            {
                'car': self.car.id,
                'pickup_hub': self.hub1.id,
                'dropoff_hub': self.hub2.id,
                'pickup_datetime': pickup_dt.isoformat(),
                'return_datetime': return_dt.isoformat(),
                'customer_notes': 'Need child seat.',
            },
            format='json',
        )
        self.assertEqual(book_res.status_code, 201)
        booking_id = book_res.data['id']
        self.assertEqual(book_res.data['total_price'], '5000.00')

        # 3. Overlapping booking must be rejected
        conflict_res = self.api.post(
            '/api/bookings',
            {
                'car': self.car.id,
                'pickup_hub': self.hub1.id,
                'dropoff_hub': self.hub2.id,
                'pickup_datetime': (pickup_dt + timedelta(hours=4)).isoformat(),
                'return_datetime': (return_dt + timedelta(hours=4)).isoformat(),
            },
            format='json',
        )
        self.assertEqual(conflict_res.status_code, 400)

        # 4. Staff approves booking, records pickup and return handovers
        self.api.logout()
        self.api.credentials()
        staff_login = self.api.post(
            '/api/auth/login',
            {'identifier': 'staff_bom@longdrivego.local', 'password': 'StaffPassword123!'},
            format='json',
        )
        self.assertEqual(staff_login.status_code, 200)
        staff_token = staff_login.data['token']
        self.api.credentials(HTTP_AUTHORIZATION=f'Token {staff_token}')

        self.assertEqual(self.api.get('/staff/').status_code, 200)
        self.assertEqual(self.api.get('/admin-panel/').status_code, 403)

        approve_res = self.api.post(f'/api/bookings/{booking_id}/approve')
        self.assertEqual(approve_res.status_code, 200)
        self.assertEqual(approve_res.data['status'], WebBooking.Status.APPROVED)

        pickup_res = self.api.post(
            '/api/handovers/pickup',
            {
                'booking': booking_id,
                'mileage': 12000,
                'fuel_level': 95,
                'vehicle_condition': 'No dents, spotless cabin.',
            },
            format='json',
        )
        self.assertEqual(pickup_res.status_code, 201)
        self.car.refresh_from_db()
        self.assertEqual(self.car.status, WebCar.Status.RENTED)

        # Return mileage less than pickup must fail
        bad_return = self.api.post(
            '/api/handovers/return',
            {
                'booking': booking_id,
                'mileage': 11900,
                'fuel_level': 80,
                'vehicle_condition': 'Good',
            },
            format='json',
        )
        self.assertEqual(bad_return.status_code, 400)

        return_res = self.api.post(
            '/api/handovers/return',
            {
                'booking': booking_id,
                'mileage': 12450,
                'fuel_level': 90,
                'vehicle_condition': 'Returned clean at Pune hub.',
                'additional_charges': '250.00',
            },
            format='json',
        )
        self.assertEqual(return_res.status_code, 201)

        self.car.refresh_from_db()
        self.assertEqual(self.car.status, WebCar.Status.AVAILABLE)
        self.assertEqual(self.car.mileage, 12450)
        self.assertEqual(self.car.hub_id, self.hub2.id)

        # 5. Admin dashboard KPIs reflect completed booking + handover revenue
        self.api.logout()
        self.api.credentials()
        admin_login = self.api.post(
            '/api/auth/login',
            {'identifier': 'admin1', 'password': 'AdminPassword123!'},
            format='json',
        )
        self.assertEqual(admin_login.status_code, 200)
        self.api.credentials(HTTP_AUTHORIZATION=f'Token {admin_login.data["token"]}')
        self.assertEqual(self.api.get('/admin-panel/').status_code, 200)

        kpi_res = self.api.get('/api/admin/dashboard')
        self.assertEqual(kpi_res.status_code, 200)
        self.assertEqual(kpi_res.data['kpis']['completed_bookings'], 1)
        self.assertEqual(kpi_res.data['kpis']['total_revenue'], '5250.00')

        # 6. Customer received notifications throughout lifecycle
        customer = User.objects.get(username='aarav')
        self.assertGreaterEqual(Notification.objects.filter(user=customer).count(), 4)

    def test_booking_cancellation_and_password_reset(self):
        # Register & create a booking, then cancel it
        self.api.post(
            '/api/auth/register',
            {
                'username': 'meera',
                'email': 'meera@example.com',
                'password': 'CustomerPass123!',
                'confirm_password': 'CustomerPass123!',
            },
            format='json',
        )
        pickup_dt = timezone.now() + timedelta(days=2)
        return_dt = pickup_dt + timedelta(days=1)
        b_res = self.api.post(
            '/api/bookings',
            {
                'car': self.car.id,
                'pickup_hub': self.hub1.id,
                'dropoff_hub': self.hub1.id,
                'pickup_datetime': pickup_dt.isoformat(),
                'return_datetime': return_dt.isoformat(),
            },
            format='json',
        )
        self.assertEqual(b_res.status_code, 201)

        cancel_res = self.api.post(
            f'/api/bookings/{b_res.data["id"]}/cancel',
            {'reason': 'Plans changed'},
            format='json',
        )
        self.assertEqual(cancel_res.status_code, 200)
        self.assertEqual(cancel_res.data['status'], WebBooking.Status.CANCELLED)

        # Password reset request & confirm flow (verified via email outbox)
        mail.outbox.clear()
        reset_req = self.api.post('/api/auth/password-reset', {'email': 'meera@example.com'}, format='json')
        self.assertEqual(reset_req.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        reset_path = mail.outbox[0].body.split(': ')[-1].strip()
        parsed_qs = parse_qs(urlparse(reset_path).query)

        reset_conf = self.api.post(
            '/api/auth/password-reset/confirm',
            {
                'uid': parsed_qs['uid'][0],
                'token': parsed_qs['token'][0],
                'new_password': 'NewStrongPassword456!',
                'confirm_password': 'NewStrongPassword456!',
            },
            format='json',
        )
        self.assertEqual(reset_conf.status_code, 200)

        login_new = self.api.post(
            '/api/auth/login',
            {'identifier': 'meera@example.com', 'password': 'NewStrongPassword456!'},
            format='json',
        )
        self.assertEqual(login_new.status_code, 200)

    def test_admin_car_hub_user_crud_and_filtering(self):
        self.api.force_authenticate(user=self.admin)

        # Create hub via API
        hub_res = self.api.post(
            '/api/hubs',
            {
                'name': 'Delhi Airport Hub',
                'code': 'ldg-del-01',
                'address_line1': 'Terminal 3',
                'city': 'New Delhi',
                'state': 'Delhi',
                'postal_code': '110037',
                'phone_number': '+911122334455',
            },
            format='json',
        )
        self.assertEqual(hub_res.status_code, 201)
        new_hub_id = hub_res.data['id']
        self.assertEqual(hub_res.data['code'], 'LDG-DEL-01')

        # Create car assigned to new hub
        car_res = self.api.post(
            '/api/cars',
            {
                'hub': new_hub_id,
                'make': 'Tata',
                'model': 'Nexon EV',
                'year': 2026,
                'registration_number': 'dl01ev7777',
                'category': 'electric',
                'transmission': 'automatic',
                'fuel_type': 'electric',
                'seating_capacity': 5,
                'daily_rate': '2200.00',
                'specifications': '{"range_km": 465}',
            },
            format='json',
        )
        self.assertEqual(car_res.status_code, 201)
        self.assertEqual(car_res.data['registration_number'], 'DL01EV7777')

        # Hub cars listing & filter
        hub_cars = self.api.get(f'/api/hubs/{new_hub_id}/cars')
        self.assertEqual(hub_cars.status_code, 200)
        self.assertEqual(len(hub_cars.data), 1)

        filtered_cars = self.api.get('/api/cars', {'fuel_type': 'electric', 'hub': new_hub_id})
        self.assertEqual(filtered_cars.status_code, 200)
        self.assertEqual(len(filtered_cars.data), 1)

        # Create staff user via Admin Users API
        staff_res = self.api.post(
            '/api/admin/users',
            {
                'username': 'staff_del',
                'email': 'staff_del@longdrivego.local',
                'role': 'staff',
                'assigned_hub': new_hub_id,
                'password': 'StaffPassword123!',
            },
            format='json',
        )
        self.assertEqual(staff_res.status_code, 201)
        self.assertEqual(staff_res.data['assigned_hub'], new_hub_id)

        # Admin System Settings & CSV Report Export
        settings_get = self.api.get('/api/admin/settings')
        self.assertEqual(settings_get.status_code, 200)
        settings_patch = self.api.patch(
            '/api/admin/settings',
            {'cancellation_cutoff_hours': 4, 'company_name': 'LongDriveGo Pro'},
            format='json',
        )
        self.assertEqual(settings_patch.status_code, 200)
        self.assertEqual(settings_patch.data['cancellation_cutoff_hours'], 4)

        csv_res = self.api.get('/api/admin/reports/export')
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn('text/csv', csv_res['Content-Type'])
        self.assertIn('Booking Reference', csv_res.content.decode('utf-8'))
