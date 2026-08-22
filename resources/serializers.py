from rest_framework import serializers

from .models import Resource, TimeSlot


class TimeSlotSerializer(serializers.ModelSerializer):
    is_booked = serializers.SerializerMethodField()

    class Meta:
        model = TimeSlot
        fields = ('id', 'resource', 'start_time', 'end_time', 'is_booked')

    def get_is_booked(self, obj):
        # Uses the queryset's annotation when present (avoids one query
        # per slot); falls back to the property otherwise.
        if hasattr(obj, '_is_booked_annotated'):
            return obj._is_booked_annotated
        return obj.is_booked

    def validate(self, attrs):
        start = attrs['start_time']
        end = attrs['end_time']
        if end <= start:
            raise serializers.ValidationError('end_time must be after start_time.')

        resource = attrs['resource']
        overlap = TimeSlot.objects.filter(
            resource=resource, start_time__lt=end, end_time__gt=start
        )
        if self.instance:
            overlap = overlap.exclude(pk=self.instance.pk)
        if overlap.exists():
            raise serializers.ValidationError(
                'This time slot overlaps with an existing slot for this resource.'
            )
        return attrs


class ResourceSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source='owner.username')
    slots = TimeSlotSerializer(many=True, read_only=True)

    class Meta:
        model = Resource
        fields = (
            'id', 'name', 'description', 'owner', 'price_per_slot',
            'is_active', 'created_at', 'slots',
        )
        read_only_fields = ('id', 'created_at')
