from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from .models import User
from .tokens import email_verification_token
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_verification_email_task(self, user_id: int):
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token.make_token(user)
    link = f'{settings.SITE_URL}/api/v1/auth/verify-email/{uid}/{token}/'

    try:
        send_mail(
            subject='Verify your email',
            message=f'Click the link to verify your account:\n\n{link}',
            from_email=None,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except Exception as exc:
        raise self.retry(exc=exc)
