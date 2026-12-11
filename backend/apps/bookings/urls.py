from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import BookingViewSet, LedgerListView

router = DefaultRouter()
router.register("bookings", BookingViewSet, basename="booking")

urlpatterns = [
    path("", include(router.urls)),
    path("ledger/", LedgerListView.as_view(), name="credit-ledger"),
]
