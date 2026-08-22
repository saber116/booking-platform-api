from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from . import services
from .models import Booking
from .serializers import BookingSerializer, CreateBookingSerializer
from .tasks import send_booking_confirmation_email
from .throttling import BookingCreateThrottle


class BookingViewSet(viewsets.ModelViewSet):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def get_throttles(self):
        if self.action in ('create', 'confirm'):
            return [BookingCreateThrottle()]
        return super().get_throttles()

    def get_queryset(self):
        qs = Booking.objects.select_related('slot__resource', 'user')
        if self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        input_serializer = CreateBookingSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        booking = services.create_booking(
            user=request.user,
            slot_id=input_serializer.validated_data['slot_id'],
            idempotency_key=input_serializer.validated_data.get('idempotency_key'),
        )
        return Response(BookingSerializer(booking).data, status=201)

    def destroy(self, request, *args, **kwargs):
        booking = self.get_object()
        cancelled = services.cancel_booking(booking_id=booking.id, user=request.user)
        return Response(BookingSerializer(cancelled).data)

    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        # Stands in for a payment provider's webhook.
        booking = self.get_object()
        booking = services.confirm_booking(booking_id=booking.id)
        send_booking_confirmation_email.delay(booking.id)
        return Response(BookingSerializer(booking).data)
