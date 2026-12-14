from datetime import time, timedelta
from decimal import Decimal
from io import BytesIO
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageDraw

from apps.bookings.models import WebBooking
from apps.cars.models import WebCar
from apps.handovers.models import WebHandover
from apps.hubs.models import WebHub
from apps.users.models import Notification, SystemSetting, User

DEMO_USERNAMES = ['staff_blr', 'staff_bom', 'riya_sharma', 'aarav_patel']
DEMO_HUB_CODES = ['LDG-BLR-01', 'LDG-BOM-01', 'LDG-DEL-01']
DEMO_REG_NUMBERS = [
    'KA01LD1001',
    'KA01LD1002',
    'MH02LD2001',
    'MH02LD2002',
    'DL01LD3001',
    'DL01LD3002',
]


def _make_car_image(make, model, category, bg_hex):
    """Generate a clean branded PNG preview image for a demo vehicle."""
    img = Image.new('RGB', (800, 450), bg_hex)
    draw = ImageDraw.Draw(img)
    draw.rectangle([28, 28, 772, 422], outline='#8C6A1F', width=4)
    draw.rectangle([48, 320, 752, 400], fill='#093632')
    draw.text((54, 60), 'LONGDRIVEGO FLEET', fill='#F6EFE0')
    draw.text((54, 150), f'{make} {model}'.upper(), fill='#FFFFFF')
    draw.text((54, 210), f'CATEGORY: {category.upper()}', fill='#E2E8F0')
    draw.text((64, 348), 'INSPECTED & VERIFIED VEHICLE', fill='#F6EFE0')
    buf = BytesIO()
    img.save(buf, format='PNG')
    return ContentFile(buf.getvalue(), name=f'{make.lower()}_{model.lower().replace(" ", "_")}.png')


class Command(BaseCommand):
    help = 'Seed or clear LongDriveGo demonstration data across hubs, cars, users, bookings, and handovers.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Remove seeded demo records instead of creating them.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options['clear']:
            WebHandover.objects.filter(booking__car__registration_number__in=DEMO_REG_NUMBERS).delete()
            Notification.objects.filter(user__username__in=DEMO_USERNAMES).delete()
            WebBooking.objects.filter(car__registration_number__in=DEMO_REG_NUMBERS).delete()
            WebCar.objects.filter(registration_number__in=DEMO_REG_NUMBERS).delete()
            User.objects.filter(username__in=DEMO_USERNAMES).delete()
            WebHub.objects.filter(code__in=DEMO_HUB_CODES).delete()
            self.stdout.write(self.style.SUCCESS('Demo data cleared successfully.'))
            return

        SystemSetting.get_solo()

        hub_blr, _ = WebHub.objects.get_or_create(
            code='LDG-BLR-01',
            defaults={
                'name': 'Bengaluru Central Hub',
                'address_line1': '42 MG Road, Ashok Nagar',
                'city': 'Bengaluru',
                'state': 'Karnataka',
                'postal_code': '560001',
                'phone_number': '+91 80-4100-1001',
                'email': 'blr@longdrivego.local',
                'opening_time': time(6, 0),
                'closing_time': time(23, 0),
            },
        )
        hub_bom, _ = WebHub.objects.get_or_create(
            code='LDG-BOM-01',
            defaults={
                'name': 'Mumbai Airport Hub',
                'address_line1': 'Terminal 2 Access Road, Andheri East',
                'city': 'Mumbai',
                'state': 'Maharashtra',
                'postal_code': '400099',
                'phone_number': '+91 22-4100-2001',
                'email': 'bom@longdrivego.local',
                'opening_time': time(0, 0),
                'closing_time': time(23, 59),
            },
        )
        hub_del, _ = WebHub.objects.get_or_create(
            code='LDG-DEL-01',
            defaults={
                'name': 'Delhi Connaught Hub',
                'address_line1': 'Block B, Connaught Place',
                'city': 'New Delhi',
                'state': 'Delhi',
                'postal_code': '110001',
                'phone_number': '+91 11-4100-3001',
                'email': 'del@longdrivego.local',
                'opening_time': time(6, 0),
                'closing_time': time(22, 30),
            },
        )

        staff_blr, created = User.objects.get_or_create(
            username='staff_blr',
            defaults={
                'email': 'staff.blr@longdrivego.local',
                'first_name': 'Vikram',
                'last_name': 'Nair',
                'role': User.Role.STAFF,
                'is_staff': True,
                'assigned_hub': hub_blr,
                'phone_number': '+91 98450-11111',
            },
        )
        if created:
            staff_blr.set_password('Staff@12345')
            staff_blr.save()

        staff_bom, created = User.objects.get_or_create(
            username='staff_bom',
            defaults={
                'email': 'staff.bom@longdrivego.local',
                'first_name': 'Sneha',
                'last_name': 'Kulkarni',
                'role': User.Role.STAFF,
                'is_staff': True,
                'assigned_hub': hub_bom,
                'phone_number': '+91 98200-22222',
            },
        )
        if created:
            staff_bom.set_password('Staff@12345')
            staff_bom.save()

        cust1, created = User.objects.get_or_create(
            username='riya_sharma',
            defaults={
                'email': 'riya.sharma@example.com',
                'first_name': 'Riya',
                'last_name': 'Sharma',
                'role': User.Role.CUSTOMER,
                'phone_number': '+91 99001-33333',
                'driver_license_number': 'KA01-2021-889900',
                'address': 'Indiranagar, Bengaluru',
            },
        )
        if created:
            cust1.set_password('Customer@12345')
            cust1.save()

        cust2, created = User.objects.get_or_create(
            username='aarav_patel',
            defaults={
                'email': 'aarav.patel@example.com',
                'first_name': 'Aarav',
                'last_name': 'Patel',
                'role': User.Role.CUSTOMER,
                'phone_number': '+91 98250-44444',
                'driver_license_number': 'MH02-2020-776655',
                'address': 'Bandra West, Mumbai',
            },
        )
        if created:
            cust2.set_password('Customer@12345')
            cust2.save()

        car_specs = [
            (hub_blr, 'Maruti', 'Swift ZXi', 2025, 'KA01LD1001', 'hatchback', 'manual', 'petrol', 5, 14200, '1600.00', '3000.00', '#0E4D47', {'ac': 'Automatic', 'airbags': 6}, WebCar.Status.AVAILABLE),
            (hub_blr, 'Hyundai', 'Creta SX', 2025, 'KA01LD1002', 'suv', 'automatic', 'petrol', 5, 18500, '2800.00', '5000.00', '#164E63', {'sunroof': 'Panoramic', 'carplay': 'Wireless'}, WebCar.Status.RENTED),
            (hub_bom, 'Honda', 'City VX', 2025, 'MH02LD2001', 'sedan', 'automatic', 'hybrid', 5, 9400, '2400.00', '4000.00', '#1E3A5F', {'adas': 'Honda Sensing', 'mileage_kmpl': 26}, WebCar.Status.AVAILABLE),
            (hub_bom, 'Toyota', 'Innova Hycross', 2025, 'MH02LD2002', 'mpv', 'automatic', 'hybrid', 7, 22100, '3600.00', '6000.00', '#0E4D47', {'captain_seats': 'Yes', 'ac': 'Dual Zone'}, WebCar.Status.AVAILABLE),
            (hub_del, 'Tata', 'Nexon EV Max', 2026, 'DL01LD3001', 'electric', 'automatic', 'electric', 5, 6200, '2500.00', '5000.00', '#14532D', {'range_km': 465, 'fast_charge': '56 min'}, WebCar.Status.AVAILABLE),
            (hub_del, 'BMW', '330Li M Sport', 2025, 'DL01LD3002', 'luxury', 'automatic', 'petrol', 5, 8100, '7500.00', '15000.00', '#312E81', {'drive_mode': 'Sport+', 'interior': 'Cognac Leather'}, WebCar.Status.AVAILABLE),
        ]

        cars = {}
        for hub, make, model, year, reg, cat, trans, fuel, seats, mileage, rate, dep, color, specs, st in car_specs:
            car, car_created = WebCar.objects.get_or_create(
                registration_number=reg,
                defaults={
                    'hub': hub,
                    'make': make,
                    'model': model,
                    'year': year,
                    'category': cat,
                    'transmission': trans,
                    'fuel_type': fuel,
                    'seating_capacity': seats,
                    'mileage': mileage,
                    'daily_rate': Decimal(rate),
                    'security_deposit': Decimal(dep),
                    'specifications': specs,
                    'description': f'Well-maintained {year} {make} {model} stationed at {hub.name}.',
                    'status': st,
                },
            )
            if car_created or not car.image:
                car.image.save(
                    f'{reg.lower()}.png',
                    _make_car_image(make, model, cat, color),
                    save=True,
                )
            cars[reg] = car

        now = timezone.now()
        admin_user = User.objects.filter(role=User.Role.ADMIN).first() or staff_blr

        # Seed 4 bookings only if none exist for demo cars yet
        if not WebBooking.objects.filter(car__registration_number__in=DEMO_REG_NUMBERS).exists():
            # 1. Completed booking with pickup + return handovers
            b_done = WebBooking.objects.create(
                customer=cust1,
                car=cars['KA01LD1001'],
                pickup_hub=hub_blr,
                dropoff_hub=hub_blr,
                pickup_datetime=now - timedelta(days=5),
                return_datetime=now - timedelta(days=3),
                total_days=2,
                daily_rate=cars['KA01LD1001'].daily_rate,
                total_price=Decimal('3200.00'),
                status=WebBooking.Status.COMPLETED,
                reviewed_by=admin_user,
                customer_notes='Weekend Mysore highway trip.',
            )
            WebHandover.objects.create(
                booking=b_done,
                staff=staff_blr,
                handover_type=WebHandover.HandoverType.PICKUP,
                handover_datetime=now - timedelta(days=5),
                mileage=13820,
                fuel_level=100,
                vehicle_condition='Clean exterior and fresh cabin.',
            )
            WebHandover.objects.create(
                booking=b_done,
                staff=staff_blr,
                handover_type=WebHandover.HandoverType.RETURN,
                handover_datetime=now - timedelta(days=3),
                mileage=14200,
                fuel_level=95,
                vehicle_condition='Returned on time, no damage.',
                additional_charges=Decimal('0.00'),
            )

            # 2. Active rental (awaiting return in Staff Panel)
            b_active = WebBooking.objects.create(
                customer=cust2,
                car=cars['KA01LD1002'],
                pickup_hub=hub_blr,
                dropoff_hub=hub_bom,
                pickup_datetime=now - timedelta(days=1),
                return_datetime=now + timedelta(days=2),
                total_days=3,
                daily_rate=cars['KA01LD1002'].daily_rate,
                total_price=Decimal('8400.00'),
                status=WebBooking.Status.ACTIVE,
                reviewed_by=staff_blr,
                customer_notes='Inter-city drive Bengaluru to Mumbai.',
            )
            WebHandover.objects.create(
                booking=b_active,
                staff=staff_blr,
                handover_type=WebHandover.HandoverType.PICKUP,
                handover_datetime=now - timedelta(days=1),
                mileage=18500,
                fuel_level=100,
                vehicle_condition='Spare tire and documents verified.',
            )

            # 3. Approved booking (ready for pickup in Staff Panel)
            b_approved = WebBooking.objects.create(
                customer=cust1,
                car=cars['MH02LD2001'],
                pickup_hub=hub_bom,
                dropoff_hub=hub_bom,
                pickup_datetime=now + timedelta(hours=6),
                return_datetime=now + timedelta(days=2, hours=6),
                total_days=2,
                daily_rate=cars['MH02LD2001'].daily_rate,
                total_price=Decimal('4800.00'),
                status=WebBooking.Status.APPROVED,
                reviewed_by=staff_bom,
                customer_notes='Airport arrival pickup.',
            )

            # 4. Pending booking (ready for Approve/Reject in Staff & Admin Panels)
            b_pending = WebBooking.objects.create(
                customer=cust2,
                car=cars['DL01LD3001'],
                pickup_hub=hub_del,
                dropoff_hub=hub_del,
                pickup_datetime=now + timedelta(days=3),
                return_datetime=now + timedelta(days=5),
                total_days=2,
                daily_rate=cars['DL01LD3001'].daily_rate,
                total_price=Decimal('5000.00'),
                status=WebBooking.Status.PENDING,
                customer_notes='Please ensure 90%+ battery charge at pickup.',
            )

            Notification.objects.create(
                user=cust1,
                title=f'Booking {b_approved.booking_reference} Approved',
                message='Your Honda City VX reservation at Mumbai Airport Hub is approved and ready for pickup.',
                category=Notification.Category.BOOKING,
                related_booking=b_approved,
            )
            Notification.objects.create(
                user=cust2,
                title=f'Booking {b_pending.booking_reference} Pending Review',
                message='Your Tata Nexon EV Max reservation is awaiting confirmation.',
                category=Notification.Category.BOOKING,
                related_booking=b_pending,
            )

        self.stdout.write(self.style.SUCCESS('Demo data seeded successfully.'))
