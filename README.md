# LongDriveGo – Car Rental Management System

A full-stack Car Rental Management Platform built with **Django**, **Django REST Framework**, **PostgreSQL**, **HTML5**, **Tailwind CSS**, and **JavaScript**.

## Architecture

- **Public Website** (`web/public-website/`): Homepage (`/`), Fleet (`/cars/`, `/cars/<id>/`), Hubs (`/hubs/`), About (`/about/`), Contact (`/contact/`), Login (`/login/`), Register (`/register/`), Password Reset (`/password-reset/`)
- **User Panel** (`web/user-panel/`): Customer Dashboard (`/dashboard/`), Bookings & History (`/dashboard/bookings/`), Notifications (`/dashboard/notifications/`), Profile & Security (`/dashboard/profile/`)
- **Staff Panel** (`web/staff-panel/`): Hub Handover Operations (`/staff/`) for booking verification, vehicle pickup, and return inspection
- **Web Admin** (`web/web-admin/`): Centralized Administration (`/admin-panel/`) for KPIs, reports, cars, hubs, bookings, handovers, and user/staff management
- **Shared UI** (`web/shared-ui/`, `templates/`): Reusable layouts, components, Tailwind theme (`#0E4D47`, `#8C6A1F`, `#B4552B`), and CSRF-aware API helper (`shared-ui/js/api.js`)

## Local Setup

1. Copy `.env.example` to `.env` and set `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, and PostgreSQL credentials for `longdrivego_db`.
2. Start PostgreSQL 17 on port `5432`:
   ```powershell
   pg_ctl -D "$env:LOCALAPPDATA\PostgreSQL\data" -l "$env:LOCALAPPDATA\PostgreSQL\postgres.log" start
   ```
3. Install Python dependencies into `.venv`:
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
4. Build Tailwind CSS:
   ```powershell
   npm install
   npm run build:css
   ```
5. Run migrations and create an administrator account:
   ```powershell
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py createsuperuser
   ```
6. Run the automated test suite:
   ```powershell
   .\.venv\Scripts\python.exe manage.py test
   ```
7. Start the server:
   ```powershell
   .\.venv\Scripts\python.exe manage.py runserver
   ```

## Key API Endpoints

- `GET /api/health` — Service health check
- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET/PATCH /api/auth/profile`
- `POST /api/auth/change-password`, `POST /api/auth/password-reset`, `POST /api/auth/password-reset/confirm`
- `GET/POST /api/hubs`, `GET/PATCH/DELETE /api/hubs/<id>`, `GET /api/hubs/<id>/cars`
- `GET/POST /api/cars`, `GET/PATCH/DELETE /api/cars/<id>`, `GET /api/cars/<id>/availability`
- `GET/POST /api/bookings`, `GET /api/bookings/stats`, `GET /api/bookings/<id>`, `POST /api/bookings/<id>/{cancel,approve,reject}`
- `GET /api/handovers`, `POST /api/handovers/pickup`, `POST /api/handovers/return`
- `GET /api/staff/dashboard`, `GET /api/admin/dashboard`, `GET/POST /api/admin/users`
- `GET /api/notifications`, `POST /api/notifications/<id>/read`, `POST /api/notifications/read-all`
