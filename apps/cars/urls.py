from django.urls import path

from .views import CarAvailabilityAPIView, CarDetailAPIView, CarListCreateAPIView

urlpatterns = [
    path('cars', CarListCreateAPIView.as_view(), name='api-cars-list'),
    path('cars/<int:pk>', CarDetailAPIView.as_view(), name='api-cars-detail'),
    path('cars/<int:pk>/availability', CarAvailabilityAPIView.as_view(), name='api-cars-availability'),
]
