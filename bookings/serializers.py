from rest_framework import serializers

from .models import Booking


class BookingSerializer(serializers.ModelSerializer):
    user = serializers.ReadOnlyField(source='user.username')
    resource_name = serializers.ReadOnlyField(source='slot.resource.name')

    class Meta:
        model = Booking
        fields = (
            'id', 'user', 'slot', 'resource_name', 'status',
            'idempotency_key', 'created_at', 'updated_at',
        )
        read_only_fields = ('id', 'status', 'created_at', 'updated_at')


class CreateBookingSerializer(serializers.Serializer):
    slot_id = serializers.IntegerField()
    idempotency_key = serializers.UUIDField(required=False)
