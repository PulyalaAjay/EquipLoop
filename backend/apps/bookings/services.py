from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Avg

from apps.listings.models import Listing
from .models import Booking, CreditTransaction, Review, generate_handoff_code

User = get_user_model()

ACTIVE_CALENDAR_STATUSES = [
    Booking.Status.APPROVED,
    Booking.Status.CHECKED_OUT,
    Booking.Status.RETURNED,
]


class BookingRuleError(Exception):
    """Domain validation error with field context for both DRF and Django Forms."""

    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field
        self.message = message


class BookingPermissionError(Exception):
    """Raised when an actor lacks permission for a booking state transition."""


def has_tool_date_conflict(listing: Listing, start_date, end_date, exclude_id=None) -> bool:
    if listing.kind != Listing.Kind.TOOL:
        return False
    qs = Booking.objects.filter(
        listing=listing,
        status__in=ACTIVE_CALENDAR_STATUSES,
        start_date__lte=end_date,
        end_date__gte=start_date,
    )
    if exclude_id:
        qs = qs.exclude(id=exclude_id)
    return qs.exists()


def _get_locked_booking(booking_id) -> Booking:
    return (
        Booking.objects.select_for_update()
        .select_related("listing", "listing__owner", "borrower")
        .get(pk=booking_id)
    )


def _refund_escrow(booking: Booking, description: str) -> None:
    total_refund = booking.total_credits + booking.deposit_held
    borrower = User.objects.select_for_update().get(pk=booking.borrower_id)
    borrower.credit_balance += total_refund
    borrower.save(update_fields=["credit_balance"])
    CreditTransaction.objects.create(
        user=borrower,
        booking=booking,
        amount=total_refund,
        tx_type=CreditTransaction.TxType.REFUND,
        description=description,
        balance_after=borrower.credit_balance,
    )


@transaction.atomic
def create_booking_with_escrow(
    *,
    listing_id,
    borrower_user,
    start_date,
    end_date,
    units: int = 1,
    borrower_note: str = "",
) -> Booking:
    if end_date < start_date:
        raise BookingRuleError("end_date", "End date cannot be earlier than start date.")

    listing = (
        Listing.objects.select_for_update()
        .select_related("owner")
        .filter(id=listing_id)
        .first()
    )
    if not listing:
        raise BookingRuleError("listing", "Listing not found.")
    if not listing.is_available:
        raise BookingRuleError("listing", "This listing is currently paused.")
    if listing.owner_id == borrower_user.id:
        raise BookingRuleError("listing", "You cannot borrow your own listing.")

    if has_tool_date_conflict(listing, start_date, end_date):
        raise BookingRuleError("start_date", "Those dates overlap with an active booking.")

    day_span = (end_date - start_date).days + 1
    resolved_units = day_span if listing.unit_label == Listing.UnitLabel.DAY else max(1, units)
    total_credits = resolved_units * listing.credits_per_unit
    deposit_held = listing.deposit_credits if listing.kind == Listing.Kind.TOOL else 0
    total_required = total_credits + deposit_held

    borrower = User.objects.select_for_update().get(pk=borrower_user.pk)
    if borrower.credit_balance < total_required:
        raise BookingRuleError(
            "credits",
            (
                f"Insufficient Loop Credits. Need {total_required} "
                f"({total_credits} usage + {deposit_held} refundable deposit), "
                f"you have {borrower.credit_balance}."
            ),
        )

    borrower.credit_balance -= total_required
    borrower.save(update_fields=["credit_balance"])

    booking = Booking.objects.create(
        listing=listing,
        borrower=borrower,
        start_date=start_date,
        end_date=end_date,
        units=resolved_units,
        total_credits=total_credits,
        deposit_held=deposit_held,
        status=Booking.Status.REQUESTED,
        borrower_note=borrower_note,
    )

    CreditTransaction.objects.create(
        user=borrower,
        booking=booking,
        amount=-total_required,
        tx_type=CreditTransaction.TxType.ESCROW_HOLD,
        description=f"Escrow hold for {listing.title}",
        balance_after=borrower.credit_balance,
    )
    return booking


@transaction.atomic
def approve_booking(*, booking_id, actor, owner_note: str | None = None) -> Booking:
    booking = _get_locked_booking(booking_id)
    if booking.listing.owner_id != actor.id:
        raise BookingPermissionError("Only the listing owner can approve this request.")
    if booking.status != Booking.Status.REQUESTED:
        raise BookingRuleError("status", "Only requested bookings can be approved.")
    if has_tool_date_conflict(
        booking.listing, booking.start_date, booking.end_date, exclude_id=booking.id
    ):
        raise BookingRuleError(
            "start_date", "Cannot approve: dates now conflict with another booking."
        )

    booking.status = Booking.Status.APPROVED
    booking.handoff_code = generate_handoff_code()
    if owner_note is not None:
        booking.owner_note = owner_note
    booking.save(update_fields=["status", "handoff_code", "owner_note", "updated_at"])
    return booking


@transaction.atomic
def decline_booking(*, booking_id, actor, owner_note: str | None = None) -> Booking:
    booking = _get_locked_booking(booking_id)
    if booking.listing.owner_id != actor.id:
        raise BookingPermissionError("Only the listing owner can decline this request.")
    if booking.status not in (Booking.Status.REQUESTED, Booking.Status.APPROVED):
        raise BookingRuleError("status", "Cannot decline a booking in this state.")

    _refund_escrow(booking, f"Declined refund for {booking.listing.title}")
    booking.status = Booking.Status.DECLINED
    if owner_note is not None:
        booking.owner_note = owner_note
    booking.save(update_fields=["status", "owner_note", "updated_at"])
    return booking


@transaction.atomic
def cancel_booking(*, booking_id, actor) -> Booking:
    booking = _get_locked_booking(booking_id)
    if booking.borrower_id != actor.id:
        raise BookingPermissionError("Only the borrower can cancel this booking.")
    if booking.status not in (Booking.Status.REQUESTED, Booking.Status.APPROVED):
        raise BookingRuleError(
            "status", "Checked-out or completed bookings cannot be cancelled."
        )

    _refund_escrow(booking, f"Cancelled refund for {booking.listing.title}")
    booking.status = Booking.Status.CANCELLED
    booking.save(update_fields=["status", "updated_at"])
    return booking


@transaction.atomic
def checkout_booking(
    *,
    booking_id,
    actor,
    handoff_code: str,
    condition_on_checkout: str = "Verified in good working condition",
) -> Booking:
    booking = _get_locked_booking(booking_id)
    if actor.id not in (booking.borrower_id, booking.listing.owner_id):
        raise BookingPermissionError("Not authorized for this booking.")
    if booking.status != Booking.Status.APPROVED:
        raise BookingRuleError("status", "Booking must be approved before checkout.")

    if handoff_code.strip().upper() != booking.handoff_code:
        raise BookingRuleError("handoff_code", "Invalid 6-character handoff code.")

    booking.status = Booking.Status.CHECKED_OUT
    booking.condition_on_checkout = condition_on_checkout or "Verified in good working condition"
    booking.save(update_fields=["status", "condition_on_checkout", "updated_at"])
    return booking


@transaction.atomic
def return_booking(
    *,
    booking_id,
    actor,
    condition_on_return: str = "Returned clean and functional",
) -> Booking:
    booking = _get_locked_booking(booking_id)
    if actor.id not in (booking.borrower_id, booking.listing.owner_id):
        raise BookingPermissionError("Not authorized for this booking.")
    if booking.status != Booking.Status.CHECKED_OUT:
        raise BookingRuleError("status", "Item must be checked out before return.")

    booking.status = Booking.Status.RETURNED
    booking.condition_on_return = condition_on_return or "Returned clean and functional"
    booking.save(update_fields=["status", "condition_on_return", "updated_at"])
    return booking


@transaction.atomic
def complete_booking(
    *, booking_id, actor, condition_on_return: str | None = None
) -> Booking:
    booking = _get_locked_booking(booking_id)
    if booking.listing.owner_id != actor.id:
        raise BookingPermissionError("Only the lender can verify & complete the exchange.")
    if booking.status not in (Booking.Status.CHECKED_OUT, Booking.Status.RETURNED):
        raise BookingRuleError(
            "status", "Booking must be checked out or returned before completion."
        )

    borrower = User.objects.select_for_update().get(pk=booking.borrower_id)
    owner = User.objects.select_for_update().get(pk=booking.listing.owner_id)
    listing = Listing.objects.select_for_update().get(pk=booking.listing_id)

    if booking.deposit_held > 0:
        borrower.credit_balance += booking.deposit_held
        CreditTransaction.objects.create(
            user=borrower,
            booking=booking,
            amount=booking.deposit_held,
            tx_type=CreditTransaction.TxType.ESCROW_RELEASE,
            description=f"Deposit released for {listing.title}",
            balance_after=borrower.credit_balance,
        )

    owner.credit_balance += booking.total_credits
    owner.completed_exchanges += 1
    borrower.completed_exchanges += 1
    listing.times_shared += 1

    CreditTransaction.objects.create(
        user=owner,
        booking=booking,
        amount=booking.total_credits,
        tx_type=CreditTransaction.TxType.LENDING_EARNED,
        description=f"Earned for sharing {listing.title}",
        balance_after=owner.credit_balance,
    )

    borrower.save(update_fields=["credit_balance", "completed_exchanges"])
    owner.save(update_fields=["credit_balance", "completed_exchanges"])
    listing.save(update_fields=["times_shared"])

    booking.status = Booking.Status.COMPLETED
    if condition_on_return:
        booking.condition_on_return = condition_on_return
    booking.save(update_fields=["status", "condition_on_return", "updated_at"])
    return booking


@transaction.atomic
def submit_booking_review(
    *, booking_id, actor, rating: int, comment: str = ""
) -> Review:
    booking = _get_locked_booking(booking_id)
    if booking.borrower_id != actor.id:
        raise BookingPermissionError("Only the borrower can review this exchange.")
    if booking.status != Booking.Status.COMPLETED:
        raise BookingRuleError("status", "You can only review completed exchanges.")
    if hasattr(booking, "review"):
        raise BookingRuleError("review", "This exchange already has a review.")

    review_obj = Review.objects.create(
        booking=booking,
        reviewer=actor,
        reviewee=booking.listing.owner,
        rating=rating,
        comment=comment,
    )

    avg = Review.objects.filter(reviewee=booking.listing.owner).aggregate(
        avg=Avg("rating")
    )["avg"]
    if avg is not None:
        owner = User.objects.select_for_update().get(pk=booking.listing.owner_id)
        owner.trust_score = round(avg, 2)
        owner.save(update_fields=["trust_score"])

    return review_obj
