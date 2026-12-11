from django.db.models import Q
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from .models import Booking, CreditTransaction
from .serializers import (
    BookingCreateSerializer,
    BookingSerializer,
    CreditTransactionSerializer,
    ReviewSerializer,
)
from .services import (
    BookingPermissionError,
    BookingRuleError,
    approve_booking,
    cancel_booking,
    checkout_booking,
    complete_booking,
    create_booking_with_escrow,
    decline_booking,
    return_booking,
    submit_booking_review,
)


def _call_service(fn, **kwargs):
    try:
        return fn(**kwargs)
    except BookingPermissionError as exc:
        raise PermissionDenied(str(exc)) from exc
    except BookingRuleError as exc:
        raise ValidationError({exc.field: exc.message}) from exc


class BookingViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        qs = (
            Booking.objects.select_related(
                "listing", "listing__owner", "borrower", "review", "review__reviewer"
            )
            .filter(Q(borrower=user) | Q(listing__owner=user))
            .distinct()
        )
        role = self.request.query_params.get("role")
        if role == "borrowing":
            qs = qs.filter(borrower=user)
        elif role == "lending":
            qs = qs.filter(listing__owner=user)
        return qs

    def get_serializer_class(self):
        if self.action == "create":
            return BookingCreateSerializer
        return BookingSerializer

    def create(self, request, *args, **kwargs):
        serializer = BookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        booking = _call_service(
            create_booking_with_escrow,
            listing_id=data["listing"],
            borrower_user=request.user,
            start_date=data["start_date"],
            end_date=data["end_date"],
            units=data.get("units", 1),
            borrower_note=data.get("borrower_note", ""),
        )
        output = BookingSerializer(booking, context={"request": request}).data
        return Response(output, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        booking = _call_service(
            approve_booking,
            booking_id=pk,
            actor=request.user,
            owner_note=request.data.get("owner_note"),
        )
        return Response(BookingSerializer(booking, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def decline(self, request, pk=None):
        booking = _call_service(
            decline_booking,
            booking_id=pk,
            actor=request.user,
            owner_note=request.data.get("owner_note"),
        )
        return Response(BookingSerializer(booking, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        booking = _call_service(cancel_booking, booking_id=pk, actor=request.user)
        return Response(BookingSerializer(booking, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def checkout(self, request, pk=None):
        booking = _call_service(
            checkout_booking,
            booking_id=pk,
            actor=request.user,
            handoff_code=str(request.data.get("handoff_code", "")),
            condition_on_checkout=request.data.get(
                "condition_on_checkout", "Verified in good working condition"
            ),
        )
        return Response(BookingSerializer(booking, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def return_item(self, request, pk=None):
        booking = _call_service(
            return_booking,
            booking_id=pk,
            actor=request.user,
            condition_on_return=request.data.get(
                "condition_on_return", "Returned clean and functional"
            ),
        )
        return Response(BookingSerializer(booking, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        booking = _call_service(
            complete_booking,
            booking_id=pk,
            actor=request.user,
            condition_on_return=request.data.get("condition_on_return"),
        )
        return Response(BookingSerializer(booking, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review_obj = _call_service(
            submit_booking_review,
            booking_id=pk,
            actor=request.user,
            rating=serializer.validated_data["rating"],
            comment=serializer.validated_data.get("comment", ""),
        )
        return Response(ReviewSerializer(review_obj).data, status=status.HTTP_201_CREATED)


class LedgerListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CreditTransactionSerializer

    def get_queryset(self):
        return CreditTransaction.objects.select_related(
            "booking", "booking__listing"
        ).filter(user=self.request.user)
