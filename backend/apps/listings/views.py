from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.bookings.models import Booking, CreditTransaction
from .filters import ListingFilter
from .models import Category, Listing
from .permissions import IsOwnerOrReadOnly
from .serializers import CategorySerializer, ListingDetailSerializer, ListingSerializer

User = get_user_model()


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_queryset(self):
        return Category.objects.annotate(listing_count=Count("listings"))


class ListingViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    filterset_class = ListingFilter
    search_fields = ["title", "subtitle", "description", "neighborhood", "category__name"]
    ordering_fields = ["created_at", "credits_per_unit", "times_shared"]
    ordering = ["-featured", "-created_at"]

    def get_queryset(self):
        qs = (
            Listing.objects.select_related("owner", "category")
            .prefetch_related("bookings__review")
            .all()
        )
        mine = self.request.query_params.get("mine")
        if mine in ("true", "1") and self.request.user.is_authenticated:
            qs = qs.filter(owner=self.request.user)
        return qs

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ListingDetailSerializer
        return ListingSerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=False, methods=["get"], permission_classes=[permissions.AllowAny])
    def stats(self, request):
        tools_count = Listing.objects.filter(kind=Listing.Kind.TOOL).count()
        skills_count = Listing.objects.filter(kind=Listing.Kind.SKILL).count()
        completed_bookings = Booking.objects.filter(
            status=Booking.Status.COMPLETED
        ).count()
        credits_circulated = (
            CreditTransaction.objects.filter(
                tx_type=CreditTransaction.TxType.LENDING_EARNED
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )
        members_count = User.objects.count()
        return Response(
            {
                "tools_count": tools_count,
                "skills_count": skills_count,
                "completed_exchanges": completed_bookings,
                "credits_circulated": credits_circulated,
                "members_count": members_count,
            }
        )
