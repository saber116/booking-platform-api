from django.db.models import Exists, OuterRef, Prefetch
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import permissions, viewsets
from rest_framework.exceptions import PermissionDenied

from .models import Resource, TimeSlot
from .permissions import IsOwnerOrReadOnly, IsSlotResourceOwnerOrReadOnly
from .serializers import ResourceSerializer, TimeSlotSerializer


class ResourceViewSet(viewsets.ModelViewSet):
    queryset = Resource.objects.filter(is_active=True).select_related('owner').prefetch_related(
        Prefetch('slots', queryset=TimeSlot.objects.order_by('start_time'))
    )
    serializer_class = ResourceSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['owner']

    def perform_create(self, serializer):
        if self.request.user.role != 'provider':
            raise PermissionDenied('Only provider accounts can create resources.')
        serializer.save(owner=self.request.user)


class TimeSlotViewSet(viewsets.ModelViewSet):
    serializer_class = TimeSlotSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsSlotResourceOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['resource']

    def get_queryset(self):
        # Imported here, not at module level, to avoid a circular import
        # (bookings.models imports resources.models).
        from bookings.models import Booking

        active_booking = Booking.objects.filter(
            slot=OuterRef('pk'),
            status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED],
        )
        return TimeSlot.objects.select_related('resource').annotate(
            _is_booked_annotated=Exists(active_booking)
        )

    def perform_create(self, serializer):
        resource = serializer.validated_data['resource']
        if resource.owner_id != self.request.user.id:
            raise PermissionDenied('Only the resource owner can create slots.')
        serializer.save()
