from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from apps.users.permissions import get_dashboard_url_for_role, role_required


def home_view(request):
    return render(request, 'public-website/templates/home.html')


def about_view(request):
    return render(request, 'public-website/templates/about.html')


def cars_list_view(request):
    return render(request, 'public-website/templates/cars.html')


def car_detail_view(request, car_id):
    return render(request, 'public-website/templates/car_detail.html', {'car_id': car_id})


def hubs_list_view(request):
    return render(request, 'public-website/templates/hubs.html')


def contact_view(request):
    return render(request, 'public-website/templates/contact.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect(get_dashboard_url_for_role(request.user))
    return render(request, 'public-website/templates/login.html')


def register_view(request):
    if request.user.is_authenticated:
        return redirect(get_dashboard_url_for_role(request.user))
    return render(request, 'public-website/templates/register.html')


def password_reset_view(request):
    return render(request, 'public-website/templates/password_reset.html')


@login_required
def user_dashboard_view(request):
    return render(request, 'user-panel/templates/dashboard.html')


@login_required
def user_bookings_view(request):
    return render(request, 'user-panel/templates/bookings.html')


@login_required
def user_profile_view(request):
    return render(request, 'user-panel/templates/profile.html')


@login_required
def user_notifications_view(request):
    return render(request, 'user-panel/templates/notifications.html')


@role_required('staff', 'admin')
def staff_dashboard_view(request):
    return render(request, 'staff-panel/templates/dashboard.html')


@role_required('admin')
def admin_dashboard_view(request):
    return render(request, 'web-admin/templates/dashboard.html')
