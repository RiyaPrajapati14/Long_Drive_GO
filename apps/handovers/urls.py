from django.urls import path

from .views import (
    AdminBookingsExportCSVAPIView,
    AdminDashboardAPIView,
    HandoverListAPIView,
    PickupHandoverAPIView,
    ReturnHandoverAPIView,
    StaffDashboardAPIView,
)

urlpatterns = [
    path('handovers', HandoverListAPIView.as_view(), name='api-handovers-list'),
    path('handovers/pickup', PickupHandoverAPIView.as_view(), name='api-handovers-pickup'),
    path('handovers/return', ReturnHandoverAPIView.as_view(), name='api-handovers-return'),
    path('staff/dashboard', StaffDashboardAPIView.as_view(), name='api-staff-dashboard'),
    path('admin/dashboard', AdminDashboardAPIView.as_view(), name='api-admin-dashboard'),
    path('admin/reports/export', AdminBookingsExportCSVAPIView.as_view(), name='api-admin-reports-export'),
]
