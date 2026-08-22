import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('booking_platform')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

app.conf.beat_schedule = {
    'auto-cancel-expired-pending-bookings': {
        'task': 'bookings.tasks.cancel_expired_pending_bookings',
        'schedule': crontab(minute='*/1'),
    },
}
