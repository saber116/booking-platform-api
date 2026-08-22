from django.contrib import admin

from .models import Resource, TimeSlot


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'price_per_slot', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ('resource', 'start_time', 'end_time', 'is_booked')
    list_filter = ('resource',)
