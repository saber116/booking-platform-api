from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = 'customer', 'Customer'
        PROVIDER = 'provider', 'Provider'

    phone_number = models.CharField(max_length=20, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    # null=True so multiple blank emails don't collide on the unique index.
    email = models.EmailField(unique=True, blank=True, null=True)

    def __str__(self):
        return f'{self.username} ({self.role})'
