# LongDriveGo – Car Rental Management System

A full-stack **Car Rental Management Platform** built with **Django**, **Django REST Framework**, **PostgreSQL**, **HTML5**, **Tailwind CSS v4**, and **JavaScript**. It unifies a public rental storefront, customer dashboard, hub staff handover console, and centralized web admin portal in one codebase.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Backend Framework** | Django `6.1.1`, Django REST Framework `3.18.3` |
| **Database** | PostgreSQL (`psycopg` `3.3.10`) |
| **Frontend & Styling** | Django Templates, Tailwind CSS `4.3.5` (`@tailwindcss/cli`), Vanilla JS |
| **Static & Media** | WhiteNoise `6.12.0`, Pillow `13.0.0` |
| **Production WSGI** | Waitress `3.0.2` |

---

## Brand Color Palette

Defined in [`static/css/input.css`](static/css/input.css):

| Token | Hex | Usage |
| --- | --- | --- |
| `--color-brand-navy` / `-dark` | `#0E4D47` / `#093632` | Header, footer, primary structural surfaces |
| `--color-brand-gold` / `-light` | `#8C6A1F` / `#F6EFE0` | Brand badges, accents, highlights |
| `--color-brand-rust` / `-dark` | `#B4552B` / `#93421E` | Primary CTAs, action buttons |

---

## Project Structure

```text
Car_Rental_Management_System/
├── LongDriveGo/                  # Core Django project configuration
│   ├── settings.py               # PostgreSQL, DRF, WhiteNoise, static/media & security config
│   ├── urls.py                   # Web portal routes + /api/ routing
│   ├── views.py                  # GET /api/health and POST /api/contact
│   ├── web_views.py              # Template views for public, user, staff, and admin portals
│   └── tests.py                  # Week 1 schema/template tests + end-to-end workflow tests
├── apps/                         # Modular Django apps (models, serializers, services, APIs)
│   ├── users/                    # Custom User model, auth, notifications, system settings, seed_demo_data
│   ├── hubs/                     # Pickup/drop-off hub management
│   ├── cars/                     # Fleet catalog, specs, pricing, availability
│   ├── bookings/                 # Reservation lifecycle, overlap checks, approve/reject/cancel
│   └── handovers/                # Pickup & return vehicle inspection and custody records
├── web/                          # Portal-specific templates & client scripts
│   ├── public-website/           # Storefront, fleet search, hubs, auth pages
│   ├── user-panel/               # Customer dashboard, bookings, notifications, profile
│   ├── staff-panel/              # Staff handover operations UI & JS
│   ├── web-admin/                # Admin KPI, reports, fleet/hub/user management UI & JS
│   └── shared-ui/                # Shared panel shell & CSRF-aware API helper (js/api.js)
├── templates/                    # Base HTML layouts, responsive header/footer, 403/404 pages
├── static/                       # Tailwind input/output CSS, main.js, images
├── docs/                         # Postman collection (LongDriveGo.postman_collection.json)
├── .env.example                  # Sample environment variables
├── package.json                  # Tailwind CSS build & watch scripts
├── requirements.txt              # Python dependencies
└── start_local.ps1               # Windows helper script (migrate + runserver / Waitress)
```

---

## Web Portals & Pages

| Portal | Routes | Purpose |
| --- | --- | --- |
| **Public Website** | `/`, `/cars/`, `/cars/<id>/`, `/hubs/`, `/about/`, `/contact/`, `/login/`, `/register/`, `/password-reset/` | Browse vehicles & hubs, check availability, submit inquiries, and sign in or register |
| **User Panel** | `/dashboard/`, `/dashboard/bookings/`, `/dashboard/notifications/`, `/dashboard/profile/` | View active bookings, history, notifications, and update profile/password |
| **Staff Panel** | `/staff/` | Hub staff operations for booking review, vehicle pickup, and return inspection |
| **Web Admin** | `/admin-panel/` | Admin console for KPIs, CSV exports, fleet, hubs, bookings, handovers, and users |
| **Django Admin** | `/admin/` | Built-in Django administration interface |

---

## Database Schema

All models are persisted in PostgreSQL (`longdrivego_db`) with relational integrity constraints:

| Table | App / Model | Key Relationships & Constraints |
| --- | --- | --- |
| `users` | `apps.users.User` | Custom `AbstractUser` with `role` (`customer`, `staff`, `admin`), unique `email` & `driver_license_number`, optional FK `assigned_hub -> web_hubs` |
| `web_hubs` | `apps.hubs.WebHub` | Physical pickup/drop-off branches with unique `code` |
| `web_cars` | `apps.cars.WebCar` | Vehicles with FK `hub -> web_hubs` (`PROTECT`), unique `registration_number` & `vin`, status & daily rate |
| `web_bookings` | `apps.bookings.WebBooking` | Reservations linking `customer -> users`, `car -> web_cars`, `pickup_hub` & `dropoff_hub -> web_hubs`, `reviewed_by -> users`; enforces `return_datetime > pickup_datetime` |
| `web_handovers` | `apps.handovers.WebHandover` | Pickup/return custody & inspection logs linking `booking -> web_bookings`, `staff -> users`; unique `(booking, handover_type)` |
| `web_notifications` | `apps.users.Notification` | User notifications optionally linked to `related_booking -> web_bookings` |
| `web_system_settings` | `apps.users.SystemSetting` | Singleton platform settings (support contacts, currency, cancellation cutoff, maintenance mode) |

---

## Local Setup (Step-by-Step)

### Prerequisites
- **Python 3.12+** (tested on Python 3.14)
- **PostgreSQL** running on port `5432`
- **Node.js & npm** (for compiling Tailwind CSS)

### 1. Clone and Configure Environment Variables
Copy `.env.example` to `.env` and fill in your local values:

```powershell
Copy-Item .env.example .env
```

Update `.env`:
```env
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=longdrivego_db
DB_USER=postgres
DB_PASSWORD=your-postgres-password
DB_HOST=localhost
DB_PORT=5432
```

### 2. Create the PostgreSQL Database
Make sure PostgreSQL is running on `localhost:5432`, then create `longdrivego_db` (for example via `psql` or pgAdmin):

```sql
CREATE DATABASE longdrivego_db;
```

### 3. Create `.venv` & Install Python Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Install Node Dependencies & Build Tailwind CSS

```powershell
npm install
npm run build:css
```

During frontend development, you can watch CSS changes continuously:
```powershell
npm run watch:css
```

### 5. Run Database Migrations

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate
```

### 6. Seed Demo Data (Optional) & Create Admin User

Load sample hubs, 6 vehicles (with generated preview images), staff/customer accounts, bookings, handovers, and notifications:

```powershell
.\.venv\Scripts\python.exe manage.py seed_demo_data
```

To remove seeded demo records later:
```powershell
.\.venv\Scripts\python.exe manage.py seed_demo_data --clear
```

Seeded demo accounts created by `seed_demo_data`:
- **Staff (Bengaluru Hub)**: `staff_blr` / `Staff@12345`
- **Staff (Mumbai Hub)**: `staff_bom` / `Staff@12345`
- **Customers**: `riya_sharma` / `Customer@12345`, `aarav_patel` / `Customer@12345`

To create a superuser for `/admin/` and `/admin-panel/`:
```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

### 7. Start the Server

Run the Django development server:
```powershell
.\.venv\Scripts\python.exe manage.py runserver 8000
```

Or use the included PowerShell launcher:
```powershell
.\start_local.ps1              # Runs migrate + Django dev server on http://127.0.0.1:8000
.\start_local.ps1 -Production  # Runs migrate + collectstatic + Waitress WSGI on port 8000
```

Open `http://127.0.0.1:8000/` in your browser, or verify the API health check at `http://127.0.0.1:8000/api/health`.

---

## Running Tests

Run the full automated test suite (Week 1 schema/template tests + end-to-end RBAC, booking, and handover tests):

```powershell
.\.venv\Scripts\python.exe manage.py test --verbosity=2
```

---

## API Reference

Authentication uses **SessionAuthentication** (CSRF-protected for web portals via [`web/shared-ui/js/api.js`](web/shared-ui/js/api.js)) and **TokenAuthentication** (`Authorization: Token <key>`). You can also import [`docs/LongDriveGo.postman_collection.json`](docs/LongDriveGo.postman_collection.json) into Postman.

### Health & Public Contact
| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Returns `{"status": "ok", "message": "LongDriveGo API is running"}` |
| `POST` | `/api/contact` | Validates and submits a public contact inquiry |

### Authentication, Profile & Notifications
| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/auth/register` | Register a new customer account |
| `POST` | `/api/auth/login` | Sign in and obtain session + auth token |
| `POST` | `/api/auth/logout` | Sign out and invalidate session/token |
| `GET` / `PATCH` | `/api/auth/profile` | View or update authenticated user profile |
| `POST` | `/api/auth/change-password` | Change current password |
| `POST` | `/api/auth/password-reset` | Request password reset token |
| `POST` | `/api/auth/password-reset/confirm` | Confirm password reset with `uid`, `token`, and new password |
| `GET` | `/api/notifications` | List notifications for current user |
| `POST` | `/api/notifications/<id>/read` | Mark a notification as read |
| `POST` | `/api/notifications/read-all` | Mark all notifications as read |

### Hubs & Fleet
| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` / `POST` | `/api/hubs` | List active hubs or create a hub (Admin) |
| `GET` / `PATCH` / `DELETE` | `/api/hubs/<id>` | Retrieve, update, or deactivate/delete a hub |
| `GET` | `/api/hubs/<id>/cars` | List vehicles assigned to a hub |
| `GET` / `POST` | `/api/cars` | Filter/search fleet or add a vehicle (Admin) |
| `GET` / `PATCH` / `DELETE` | `/api/cars/<id>` | Retrieve, update, or delete a vehicle |
| `GET` | `/api/cars/<id>/availability` | Check vehicle availability for a date range |

### Bookings & Handovers
| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` / `POST` | `/api/bookings` | List user/hub bookings or create a reservation |
| `GET` | `/api/bookings/stats` | Booking status summary counts |
| `GET` | `/api/bookings/<id>` | View booking details |
| `POST` | `/api/bookings/<id>/cancel` | Cancel an eligible booking |
| `POST` | `/api/bookings/<id>/approve` | Approve a pending booking (Staff/Admin) |
| `POST` | `/api/bookings/<id>/reject` | Reject a pending booking (Staff/Admin) |
| `GET` | `/api/handovers` | List pickup and return handover logs (Staff/Admin) |
| `POST` | `/api/handovers/pickup` | Record vehicle pickup inspection & start rental |
| `POST` | `/api/handovers/return` | Record vehicle return inspection & complete rental |

### Staff & Admin Operations
| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/staff/dashboard` | Hub-scoped pending approvals, pickups, and returns |
| `GET` | `/api/admin/dashboard` | Platform-wide KPIs and revenue/utilization metrics |
| `GET` / `POST` | `/api/admin/users` | List or create customer/staff/admin accounts |
| `GET` / `PATCH` / `DELETE` | `/api/admin/users/<id>` | Manage individual user accounts and hub assignments |
| `GET` / `PATCH` | `/api/admin/settings` | Read or update global system settings |
| `GET` | `/api/admin/reports/export` | Export bookings report as CSV |

---

## Troubleshooting

- **`password authentication failed for user "postgres"`**: Ensure `DB_PASSWORD` in `.env` matches your local PostgreSQL password.
- **`database "longdrivego_db" does not exist`**: Create `longdrivego_db` in PostgreSQL before running `manage.py migrate`.
- **`.venv\Scripts\python.exe` fails on a newly cloned/copied folder**: Delete `.venv` and recreate it with `python -m venv .venv`, then run `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
- **Tailwind styles look unstyled after template changes**: Re-run `npm run build:css` to regenerate [`static/css/output.css`](static/css/output.css).
