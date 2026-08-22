import pytest

from bookings import services
from bookings.exceptions import BookingStateError, SlotAlreadyBookedError
from bookings.models import Booking
from bookings.tests.factories import TimeSlotFactory, UserFactory

pytestmark = pytest.mark.django_db


def test_create_booking_succeeds_for_free_slot():
    user = UserFactory()
    slot = TimeSlotFactory()

    booking = services.create_booking(user=user, slot_id=slot.id)

    assert booking.status == Booking.Status.PENDING
    assert booking.slot_id == slot.id


def test_create_booking_fails_when_slot_already_taken():
    user1, user2 = UserFactory(), UserFactory()
    slot = TimeSlotFactory()
    services.create_booking(user=user1, slot_id=slot.id)

    with pytest.raises(SlotAlreadyBookedError):
        services.create_booking(user=user2, slot_id=slot.id)


def test_create_booking_raises_not_found_for_missing_slot():
    from rest_framework.exceptions import NotFound
    user = UserFactory()

    with pytest.raises(NotFound):
        services.create_booking(user=user, slot_id=999999)


def test_create_booking_is_idempotent():
    user = UserFactory()
    slot = TimeSlotFactory()
    key = 'a1b2c3d4-0000-0000-0000-000000000001'

    first = services.create_booking(user=user, slot_id=slot.id, idempotency_key=key)
    second = services.create_booking(user=user, slot_id=slot.id, idempotency_key=key)

    assert first.id == second.id
    assert Booking.objects.filter(slot=slot).count() == 1


def test_create_booking_rejects_reused_key_for_different_slot():
    user = UserFactory()
    slot1, slot2 = TimeSlotFactory(), TimeSlotFactory()
    key = 'a1b2c3d4-0000-0000-0000-000000000002'
    services.create_booking(user=user, slot_id=slot1.id, idempotency_key=key)

    with pytest.raises(BookingStateError):
        services.create_booking(user=user, slot_id=slot2.id, idempotency_key=key)


def test_confirm_booking_transitions_status():
    user = UserFactory()
    slot = TimeSlotFactory()
    booking = services.create_booking(user=user, slot_id=slot.id)

    confirmed = services.confirm_booking(booking_id=booking.id)

    assert confirmed.status == Booking.Status.CONFIRMED


def test_confirm_booking_fails_when_not_pending():
    user = UserFactory()
    slot = TimeSlotFactory()
    booking = services.create_booking(user=user, slot_id=slot.id)
    services.confirm_booking(booking_id=booking.id)

    with pytest.raises(BookingStateError):
        services.confirm_booking(booking_id=booking.id)


def test_cancel_booking_frees_the_slot_for_others():
    user1, user2 = UserFactory(), UserFactory()
    slot = TimeSlotFactory()
    booking = services.create_booking(user=user1, slot_id=slot.id)

    services.cancel_booking(booking_id=booking.id, user=user1)
    new_booking = services.create_booking(user=user2, slot_id=slot.id)

    assert new_booking.status == Booking.Status.PENDING


def test_staff_can_cancel_any_booking():
    owner = UserFactory()
    staff = UserFactory(is_staff=True)
    slot = TimeSlotFactory()
    booking = services.create_booking(user=owner, slot_id=slot.id)

    cancelled = services.cancel_booking(booking_id=booking.id, user=staff)

    assert cancelled.status == Booking.Status.CANCELLED
