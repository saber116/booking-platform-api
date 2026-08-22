from django.db import transaction
from rest_framework.exceptions import NotFound, PermissionDenied

from resources.models import TimeSlot

from .exceptions import BookingStateError, SlotAlreadyBookedError
from .models import Booking


@transaction.atomic
def create_booking(*, user, slot_id: int, idempotency_key=None) -> Booking:
    if idempotency_key:
        existing = Booking.objects.filter(
            idempotency_key=idempotency_key, user=user
        ).first()
        if existing:
            if existing.slot_id != slot_id:
                raise BookingStateError(
                    'This idempotency_key was already used for a different slot.'
                )
            return existing

    try:
        slot = TimeSlot.objects.select_for_update().get(id=slot_id)
    except TimeSlot.DoesNotExist:
        raise NotFound(f'Time slot {slot_id} does not exist.')

    already_taken = Booking.objects.filter(
        slot=slot, status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED]
    ).exists()
    if already_taken:
        raise SlotAlreadyBookedError(f'Slot {slot_id} is already booked.')

    booking = Booking.objects.create(
        user=user,
        slot=slot,
        status=Booking.Status.PENDING,
        **({'idempotency_key': idempotency_key} if idempotency_key else {}),
    )
    return booking


@transaction.atomic
def confirm_booking(*, booking_id: int) -> Booking:
    try:
        booking = Booking.objects.select_for_update().select_related('slot').get(id=booking_id)
    except Booking.DoesNotExist:
        raise NotFound(f'Booking {booking_id} does not exist.')

    if booking.status != Booking.Status.PENDING:
        raise BookingStateError(
            f'Booking {booking_id} is not pending (status={booking.status}).'
        )

    slot_taken = Booking.objects.filter(
        slot=booking.slot,
        status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED],
    ).exclude(id=booking.id).exists()

    if slot_taken:
        booking.status = Booking.Status.PAYMENT_FAILED
        booking.save(update_fields=['status', 'updated_at'])
        raise SlotAlreadyBookedError(
            'Slot was re-booked by another user before payment completed.'
        )

    booking.status = Booking.Status.CONFIRMED
    booking.save(update_fields=['status', 'updated_at'])
    return booking


@transaction.atomic
def cancel_booking(*, booking_id: int, user) -> Booking:
    try:
        booking = Booking.objects.select_for_update().get(id=booking_id)
    except Booking.DoesNotExist:
        raise NotFound(f'Booking {booking_id} does not exist.')

    if booking.user_id != user.id and not user.is_staff:
        raise PermissionDenied('You can only cancel your own bookings.')

    if booking.status in (Booking.Status.CANCELLED, Booking.Status.COMPLETED):
        return booking

    booking.status = Booking.Status.CANCELLED
    booking.save(update_fields=['status', 'updated_at'])
    return booking
