from django.db.models import Count, ProtectedError, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.cars.models import WebCar
from apps.cars.serializers import WebCarSerializer
from apps.users.permissions import IsAdminRole, get_effective_role
from .models import WebHub
from .serializers import WebHubSerializer


class HubListCreateAPIView(generics.ListCreateAPIView):
    """List active rental hubs (public) or create a hub (admin)."""

    serializer_class = WebHubSerializer

    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAdminRole()]

    def get_queryset(self):
        qs = WebHub.objects.annotate(
            _active_cars_count=Count('cars', filter=Q(cars__is_active=True, cars__status=WebCar.Status.AVAILABLE)),
            _total_cars_count=Count('cars', filter=Q(cars__is_active=True)),
        )
        include_inactive = self.request.query_params.get('include_inactive') == 'true'
        if not (include_inactive and get_effective_role(self.request.user) in ('staff', 'admin')):
            qs = qs.filter(is_active=True)

        city = self.request.query_params.get('city')
        q = self.request.query_params.get('q')
        if city:
            qs = qs.filter(city__icontains=city)
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q) | Q(city__icontains=q) | Q(address_line1__icontains=q))
        return qs


class HubDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve a hub (public) or update/deactivate a hub (admin)."""

    queryset = WebHub.objects.all()
    serializer_class = WebHubSerializer

    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAdminRole()]

    def destroy(self, request, *args, **kwargs):
        hub = self.get_object()
        try:
            hub.delete()
            return Response({'message': 'Hub deleted successfully.'}, status=status.HTTP_200_OK)
        except ProtectedError:
            hub.is_active = False
            hub.save(update_fields=['is_active'])
            return Response(
                {'message': 'Hub has linked cars or bookings and was deactivated instead.'},
                status=status.HTTP_200_OK,
            )


class HubCarsListAPIView(generics.ListAPIView):
    """List vehicles assigned to a specific rental hub."""

    serializer_class = WebCarSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        hub = get_object_or_404(WebHub, pk=self.kwargs['pk'])
        qs = WebCar.objects.select_related('hub').filter(hub=hub)
        if get_effective_role(self.request.user) not in ('staff', 'admin'):
            qs = qs.filter(is_active=True)
        return qs
