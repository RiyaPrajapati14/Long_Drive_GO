from django.urls import path

from .views import HubCarsListAPIView, HubDetailAPIView, HubListCreateAPIView

urlpatterns = [
    path('hubs', HubListCreateAPIView.as_view(), name='api-hubs-list'),
    path('hubs/<int:pk>', HubDetailAPIView.as_view(), name='api-hubs-detail'),
    path('hubs/<int:pk>/cars', HubCarsListAPIView.as_view(), name='api-hubs-cars'),
]
