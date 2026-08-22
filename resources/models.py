from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Resource(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='resources'
    )
    price_per_slot = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class TimeSlot(models.Model):
    resource = models.ForeignKey(Resource, on_delete=models.CASCADE, related_name='slots')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['resource', 'start_time'], name='unique_resource_slot_start'
            ),
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F('start_time')),
                name='end_time_after_start_time',
            ),
        ]
        ordering = ['start_time']

    def clean(self):
        if self.end_time and self.start_time and self.end_time <= self.start_time:
            raise ValidationError('end_time must be after start_time.')

        # A resource can't have two slots covering the same time range.
        if self.start_time and self.end_time and self.resource_id:
            overlap = TimeSlot.objects.filter(
                resource_id=self.resource_id,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time,
            )
            if self.pk:
                overlap = overlap.exclude(pk=self.pk)
            if overlap.exists():
                raise ValidationError('This slot overlaps with an existing slot.')

    def __str__(self):
        return f'{self.resource.name}: {self.start_time:%Y-%m-%d %H:%M}'

    @property
    def is_booked(self):
        return self.bookings.filter(status__in=['pending', 'confirmed']).exists()
