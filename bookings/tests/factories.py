import factory
from django.utils import timezone

from accounts.models import User
from resources.models import Resource, TimeSlot


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda n: f'user{n}')
    email = factory.LazyAttribute(lambda o: f'{o.username}@example.com')


class ResourceFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Resource

    name = factory.Sequence(lambda n: f'Resource {n}')
    owner = factory.SubFactory(UserFactory)
    price_per_slot = 50


class TimeSlotFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = TimeSlot

    resource = factory.SubFactory(ResourceFactory)
    start_time = factory.LazyFunction(lambda: timezone.now() + timezone.timedelta(days=1))
    end_time = factory.LazyFunction(
        lambda: timezone.now() + timezone.timedelta(days=1, hours=1)
    )
