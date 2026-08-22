import pytest
from rest_framework.test import APIClient

from bookings import services
from bookings.tests.factories import TimeSlotFactory, UserFactory

pytestmark = pytest.mark.django_db


def auth_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def test_user_cannot_escalate_role_via_patch_me():
    user = UserFactory(role='customer')
    client = auth_client(user)

    response = client.patch('/api/v1/auth/me/', {'role': 'provider'})

    user.refresh_from_db()
    assert response.status_code == 200
    assert user.role == 'customer'


def test_user_cannot_register_as_provider_directly():
    client = APIClient()
    response = client.post('/api/v1/auth/register/', {
        'username': 'sneaky', 'email': 'sneaky@example.com',
        'password': 'StrongPass123!', 'password_confirm': 'StrongPass123!',
        'role': 'provider',
    })
    from accounts.models import User
    user = User.objects.get(username='sneaky')
    assert response.status_code == 201
    assert user.role == 'customer'


def test_user_cannot_confirm_someone_elses_booking():
    owner, attacker = UserFactory(), UserFactory()
    slot = TimeSlotFactory()
    booking = services.create_booking(user=owner, slot_id=slot.id)
    client = auth_client(attacker)

    response = client.post(f'/api/v1/bookings/{booking.id}/confirm/')

    assert response.status_code == 404


def test_owner_can_confirm_their_own_booking():
    owner = UserFactory()
    slot = TimeSlotFactory()
    booking = services.create_booking(user=owner, slot_id=slot.id)
    client = auth_client(owner)

    response = client.post(f'/api/v1/bookings/{booking.id}/confirm/')

    assert response.status_code == 200
    assert response.data['status'] == 'confirmed'


def test_staff_can_confirm_any_booking():
    owner = UserFactory()
    staff = UserFactory(is_staff=True)
    slot = TimeSlotFactory()
    booking = services.create_booking(user=owner, slot_id=slot.id)
    client = auth_client(staff)

    response = client.post(f'/api/v1/bookings/{booking.id}/confirm/')

    assert response.status_code == 200


def test_user_cannot_edit_someone_elses_timeslot():
    slot = TimeSlotFactory()
    attacker = UserFactory()
    client = auth_client(attacker)

    response = client.patch(f'/api/v1/slots/{slot.id}/', {'start_time': slot.start_time})

    assert response.status_code == 403


def test_customer_cannot_create_resource():
    customer = UserFactory(role='customer')
    client = auth_client(customer)

    response = client.post('/api/v1/resources/', {'name': 'Room A', 'price_per_slot': 50})

    assert response.status_code == 403


def test_provider_can_create_resource():
    provider = UserFactory(role='provider')
    client = auth_client(provider)

    response = client.post('/api/v1/resources/', {'name': 'Room A', 'price_per_slot': 50})

    assert response.status_code == 201


def test_anonymous_user_can_list_resources_and_slots():
    TimeSlotFactory()
    client = APIClient()

    resources_response = client.get('/api/v1/resources/')
    slots_response = client.get('/api/v1/slots/')

    assert resources_response.status_code == 200
    assert slots_response.status_code == 200
