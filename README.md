# LongDriveGo – Car Rental Management System

A full-stack Car Rental Management Platform built with **Django**, **Django REST Framework**, **PostgreSQL**, **HTML5**, **Tailwind CSS**, and **JavaScript**.

## Project Structure

```text
Car_Rental_Management_System/
├── LongDriveGo/          # Django project settings & root URL configuration
├── apps/
│   ├── users/            # Custom User model & role-based accounts
│   ├── hubs/             # Rental hub locations
│   ├── cars/             # Vehicle fleet & specifications
│   ├── bookings/         # Reservations & pricing
│   └── handovers/        # Pickup & return inspection records
├── web/
│   ├── public-website/   # Public-facing frontend assets/pages
│   ├── user-panel/       # Customer dashboard module
│   ├── staff-panel/      # Staff pickup/return dashboard module
│   ├── web-admin/        # Centralized admin dashboard module
│   └── shared-ui/        # Reusable UI components
├── templates/            # Django HTML templates (base, header, footer)
├── static/               # Compiled CSS, JS, and static images
├── media/                # Uploaded vehicle and inspection media
├── manage.py
├── package.json
├── requirements.txt
└── .env                  # Local environment configuration (ignored by Git)
```

## Local Setup (Week 1)

1. Copy `.env.example` to `.env` and configure PostgreSQL credentials for `longdrivego_db`.
2. Ensure PostgreSQL 17 is running on port `5432`:
   ```powershell
   pg_ctl -D "$env:LOCALAPPDATA\PostgreSQL\data" -l "$env:LOCALAPPDATA\PostgreSQL\postgres.log" start
   ```
3. Install Python dependencies inside `.venv`:
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
4. Build Tailwind CSS assets:
   ```powershell
   npm install
   npm run build:css
   ```
5. Run database migrations and tests:
   ```powershell
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py test
   ```
6. Start the development server:
   ```powershell
   .\.venv\Scripts\python.exe manage.py runserver
   ```
7. Verify health endpoint at `http://localhost:8000/api/health`.
