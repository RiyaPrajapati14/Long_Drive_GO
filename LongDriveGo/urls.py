from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from .views import contact_inquiry, health_check
from .web_views import (
    about_view,
    admin_dashboard_view,
    car_detail_view,
    cars_list_view,
    contact_view,
    home_view,
    hubs_list_view,
    login_view,
    password_reset_view,
    register_view,
    staff_dashboard_view,
    user_bookings_view,
    user_dashboard_view,
    user_notifications_view,
    user_profile_view,
)

urlpatterns = [
    # Public Website
    path('', home_view, name='home'),
    path('about/', about_view, name='public-about'),
    path('cars/', cars_list_view, name='public-cars'),
    path('cars/<int:car_id>/', car_detail_view, name='public-car-detail'),
    path('hubs/', hubs_list_view, name='public-hubs'),
    path('contact/', contact_view, name='public-contact'),
    path('login/', login_view, name='login'),
    path('register/', register_view, name='register'),
    path('password-reset/', password_reset_view, name='password-reset'),

    # User Panel
    path('dashboard/', user_dashboard_view, name='user-dashboard'),
    path('dashboard/bookings/', user_bookings_view, name='user-bookings'),
    path('dashboard/profile/', user_profile_view, name='user-profile'),
    path('dashboard/notifications/', user_notifications_view, name='user-notifications'),

    # Staff Panel & Web Admin
    path('staff/', staff_dashboard_view, name='staff-dashboard'),
    path('admin-panel/', admin_dashboard_view, name='admin-dashboard'),

    # Django Admin & APIs
    path('admin/', admin.site.urls),
    path('api/health', health_check, name='api-health'),
    path('api/contact', contact_inquiry, name='api-contact'),
    path('api/', include('apps.users.urls')),
    path('api/', include('apps.hubs.urls')),
    path('api/', include('apps.cars.urls')),
    path('api/', include('apps.bookings.urls')),
    path('api/', include('apps.handovers.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
