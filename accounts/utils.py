from .tasks import send_verification_email_task


def send_verification_email(user, request=None):
    send_verification_email_task.delay(user.id)
