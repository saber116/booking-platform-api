from rest_framework.routers import DefaultRouter

from .views import ResourceViewSet, TimeSlotViewSet

router = DefaultRouter()
router.register('resources', ResourceViewSet, basename='resource')
router.register('slots', TimeSlotViewSet, basename='timeslot')

urlpatterns = router.urls
