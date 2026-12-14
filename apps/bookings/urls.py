from django.urls import path

from .views import (
    BookingApproveAPIView,
    BookingCancelAPIView,
    BookingDetailAPIView,
    BookingListCreateAPIView,
    BookingRejectAPIView,
    BookingStatsAPIView,
)

urlpatterns = [
    path('bookings', BookingListCreateAPIView.as_view(), name='api-bookings-list'),
    path('bookings/stats', BookingStatsAPIView.as_view(), name='api-bookings-stats'),
    path('bookings/<int:pk>', BookingDetailAPIView.as_view(), name='api-bookings-detail'),
    path('bookings/<int:pk>/cancel', BookingCancelAPIView.as_view(), name='api-bookings-cancel'),
    path('bookings/<int:pk>/approve', BookingApproveAPIView.as_view(), name='api-bookings-approve'),
    path('bookings/<int:pk>/reject', BookingRejectAPIView.as_view(), name='api-bookings-reject'),
]
