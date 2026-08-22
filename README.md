# Booking Platform API

Backend for reserving time-limited resources (rooms, tables, equipment,
consultation slots) built with Django REST Framework. Handles concurrent
booking attempts safely at the database level.

## Architecture

```
config/         Django project settings, URL routing, Celery app, health check
accounts/       Custom User model, JWT auth, registration, email verification
resources/      Bookable Resource + TimeSlot models, ownership permissions
bookings/       Booking model, state machine, service layer, Celery tasks
```

```mermaid
flowchart LR
    Client -->|JWT| API[DRF API Layer]
    API --> Services[bookings/services.py]
    Services -->|SELECT ... FOR UPDATE| DB[(PostgreSQL)]
    API --> Celery[Celery Worker]
    Celery --> DB
    Celery --> Broker[(Redis)]
    Beat[Celery Beat] -->|every 1 min| Celery
    Celery -->|email| Mail[Email Backend]
```

## Database schema (ER diagram)

```mermaid
erDiagram
    USER ||--o{ RESOURCE : owns
    USER ||--o{ BOOKING : makes
    RESOURCE ||--o{ TIMESLOT : has
    TIMESLOT ||--o{ BOOKING : "reserved by"

    USER {
        int id PK
        string username
        string email
        string role
        bool is_active
    }
    RESOURCE {
        int id PK
        string name
        int owner_id FK
        decimal price_per_slot
        bool is_active
    }
    TIMESLOT {
        int id PK
        int resource_id FK
        datetime start_time
        datetime end_time
    }
    BOOKING {
        int id PK
        int user_id FK
        int slot_id FK
        string status
        uuid idempotency_key
    }
```

## Concurrency: preventing double-booking

Booking a slot is a check-then-act operation: verify no active booking
exists for the slot, then create one. Without synchronization, two
concurrent requests can both pass the check before either commits,
producing two bookings for the same slot — a classic
time-of-check-to-time-of-use (TOCTOU) race.

`bookings/services.py::create_booking` closes that window with a
row-level lock:

```python
@transaction.atomic
def create_booking(*, user, slot_id, idempotency_key=None):
    slot = TimeSlot.objects.select_for_update().get(id=slot_id)
    already_taken = Booking.objects.filter(
        slot=slot, status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED]
    ).exists()
    if already_taken:
        raise SlotAlreadyBookedError(...)
    return Booking.objects.create(user=user, slot=slot, status=Booking.Status.PENDING)
```

`select_for_update()` locks the `TimeSlot` row for the duration of the
transaction. If two transactions race for the same slot, Postgres
blocks the second one at the `SELECT` until the first commits or rolls
back, so the second transaction's existence-check always runs against
the post-commit state.

`bookings/tests/test_concurrency.py` fires 10 real threads at the same
slot and asserts exactly one booking is created
(`pytest.mark.django_db(transaction=True)` is required here — the
default test transaction wrapping would hide the race entirely).

`confirm_booking` re-checks slot availability after locking, in case
the booking expired and the slot was re-booked while the confirm
request was in flight — the booking is marked `payment_failed` instead
of silently double-confirming.

`cancel_expired_pending_bookings` (Celery Beat, every minute) locks
each expired row individually before cancelling, so it can't race with
a concurrent `confirm_booking()` call on the same booking.

## Auth and email verification

New accounts are created with `is_active=False`. Registration sends a
verification link (printed to the `web` container's logs via the
console email backend in dev); the account can't log in until the
link is visited. Simple JWT's login flow rejects inactive users
automatically via Django's standard `authenticate()` check.

`role` is forced to `customer` at registration regardless of what the
client sends, and is read-only afterwards (`PATCH /me` can't change
it). Promotion to `provider` happens separately, e.g. via admin.

## Authorization rules

- Only accounts with `role=provider` can create Resources.
- Only a Resource's owner can create/edit/delete its TimeSlots.
- A Booking's confirm/cancel actions are restricted to the booking's
  owner or staff users. Non-owners get a 404 (not 403) on `confirm`,
  since the queryset excludes other users' bookings entirely.

## Running locally

```bash
cp .env.example .env
docker compose up --build
```

- API: http://localhost:8000/api/v1/
- Swagger docs: http://localhost:8000/api/docs/
- Admin: http://localhost:8000/admin/
- Health check: http://localhost:8000/health/

## Running tests

```bash
docker compose exec web pytest
```

## CI

`.github/workflows/ci.yml` runs the full test suite (including the
concurrency test) against a real Postgres + Redis service on every
push.

## API overview

| Endpoint | Description |
|---|---|
| `POST /api/v1/auth/register/` | Create account (inactive), sends verification email |
| `GET /api/v1/auth/verify-email/<uidb64>/<token>/` | Activate account |
| `POST /api/v1/auth/login/` | Obtain JWT pair (rejected until verified) |
| `GET/PATCH /api/v1/auth/me/` | Current user profile |
| `GET/POST /api/v1/resources/` | List / create bookable resources (create: provider only) |
| `GET/POST /api/v1/slots/?resource=<id>` | List / create time slots (create: resource owner only) |
| `POST /api/v1/bookings/` | Reserve a slot (`slot_id`, optional `idempotency_key`) |
| `POST /api/v1/bookings/{id}/confirm/` | Confirm a pending booking (simulates payment webhook) |
| `DELETE /api/v1/bookings/{id}/` | Cancel a booking |

## Possible extensions

- Real payment gateway integration (Stripe) instead of the mock `confirm` action
- WebSocket notifications when a watched slot frees up
- Redis caching for read-heavy resource listing endpoints
