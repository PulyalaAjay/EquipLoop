from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CategoryViewSet, ListingViewSet

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("listings", ListingViewSet, basename="listing")

urlpatterns = [
    path("", include(router.urls)),
]
