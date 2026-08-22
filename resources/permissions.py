from rest_framework import permissions


class IsOwnerOrReadOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.owner_id == request.user.id


class IsSlotResourceOwnerOrReadOnly(permissions.BasePermission):
    # TimeSlot has no owner field of its own; ownership comes from
    # the parent Resource.
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.resource.owner_id == request.user.id
