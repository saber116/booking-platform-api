from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from .models import Booking


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_booking_confirmation_email(self, booking_id: int):
    try:
        booking = Booking.objects.select_related('user', 'slot__resource').get(id=booking_id)
    except Booking.DoesNotExist:
        return
    try:
        send_mail(
            subject=f'Booking confirmed: {booking.slot.resource.name}',
            message=(
                f'Your booking for {booking.slot.resource.name} on '
                f'{booking.slot.start_time:%Y-%m-%d %H:%M} is confirmed.'
            ),
            from_email=None,
            recipient_list=[booking.user.email],
            fail_silently=False,
        )
    except Exception as exc:
        raise self.retry(exc=exc)


@shared_task
def cancel_expired_pending_bookings():
    timeout = settings.BOOKING_PENDING_TIMEOUT_MINUTES
    cutoff = timezone.now() - timedelta(minutes=timeout)

    expired_ids = list(
        Booking.objects.filter(
            status=Booking.Status.PENDING, created_at__lt=cutoff
        ).values_list('id', flat=True)
    )

    cancelled_count = 0
    for booking_id in expired_ids:
        updated = Booking.objects.filter(
            id=booking_id, status=Booking.Status.PENDING
        ).update(status=Booking.Status.CANCELLED, updated_at=timezone.now())
        cancelled_count += updated

    return f'Cancelled {cancelled_count} expired pending bookings.'
