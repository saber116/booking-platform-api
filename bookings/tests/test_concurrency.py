# transaction=True is required here: select_for_update only blocks
# across real concurrent connections, not the single transaction
# pytest-django wraps each test in by default.
import threading

import pytest
from django import db

from bookings.exceptions import SlotAlreadyBookedError
from bookings.models import Booking
from bookings.tests.factories import TimeSlotFactory, UserFactory
from bookings import services

pytestmark = pytest.mark.django_db(transaction=True)


def test_concurrent_booking_attempts_only_one_succeeds():
    slot = TimeSlotFactory()
    users = [UserFactory() for _ in range(10)]

    results = {'success': 0, 'conflict': 0}
    lock = threading.Lock()

    def attempt_booking(user):
        try:
            services.create_booking(user=user, slot_id=slot.id)
            with lock:
                results['success'] += 1
        except SlotAlreadyBookedError:
            with lock:
                results['conflict'] += 1
        finally:
            db.connections.close_all()

    threads = [threading.Thread(target=attempt_booking, args=(u,)) for u in users]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert results['success'] == 1
    assert results['conflict'] == 9
    assert Booking.objects.filter(slot=slot).count() == 1
