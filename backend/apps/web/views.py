from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.bookings.models import Booking, CreditTransaction
from apps.bookings.services import (
    ACTIVE_CALENDAR_STATUSES,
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
from apps.listings.models import Category, Listing
from .forms import BookingRequestForm, ListingCreateForm, WebLoginForm, WebRegisterForm

User = get_user_model()


def home_view(request):
    kind = request.GET.get("kind", "all")
    category_slug = request.GET.get("category", "all")
    search = request.GET.get("q", "").strip()
    neighborhood = request.GET.get("neighborhood", "").strip()

    listings_qs = Listing.objects.select_related("owner", "category").all()
    if kind in (Listing.Kind.TOOL, Listing.Kind.SKILL):
        listings_qs = listings_qs.filter(kind=kind)
    if category_slug and category_slug != "all":
        listings_qs = listings_qs.filter(category__slug=category_slug)
    if neighborhood:
        listings_qs = listings_qs.filter(neighborhood__icontains=neighborhood)
    if search:
        listings_qs = listings_qs.filter(
            Q(title__icontains=search)
            | Q(subtitle__icontains=search)
            | Q(description__icontains=search)
            | Q(neighborhood__icontains=search)
            | Q(category__name__icontains=search)
        )

    categories = Category.objects.annotate(listing_count=Count("listings"))
    if kind in (Listing.Kind.TOOL, Listing.Kind.SKILL):
        categories = categories.filter(kind=kind)

    stats = {
        "tools_count": Listing.objects.filter(kind=Listing.Kind.TOOL).count(),
        "skills_count": Listing.objects.filter(kind=Listing.Kind.SKILL).count(),
        "credits_circulated": (
            CreditTransaction.objects.filter(
                tx_type=CreditTransaction.TxType.LENDING_EARNED
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        ),
        "members_count": User.objects.count(),
    }

    return render(
        request,
        "web/home.html",
        {
            "listings": listings_qs,
            "categories": categories,
            "stats": stats,
            "filters": {
                "kind": kind,
                "category": category_slug,
                "q": search,
                "neighborhood": neighborhood,
            },
        },
    )


def listing_detail_view(request, pk):
    listing = get_object_or_404(
        Listing.objects.select_related("owner", "category"), pk=pk
    )
    booked_ranges = listing.bookings.filter(
        status__in=ACTIVE_CALENDAR_STATUSES
    ).order_by("start_date")
    recent_reviews = (
        listing.bookings.filter(review__isnull=False)
        .select_related("review", "review__reviewer")
        .order_by("-review__created_at")[:5]
    )

    if request.method == "POST":
        if not request.user.is_authenticated:
            messages.info(request, "Please sign in to request an exchange.")
            return redirect(f"/auth/?next={request.path}")

        form = BookingRequestForm(request.POST)
        if form.is_valid():
            start_date = form.cleaned_data["start_date"]
            end_date = (
                form.cleaned_data["end_date"]
                if listing.kind == Listing.Kind.TOOL
                else start_date
            )
            units = form.cleaned_data.get("units") or 1
            try:
                create_booking_with_escrow(
                    listing_id=listing.id,
                    borrower_user=request.user,
                    start_date=start_date,
                    end_date=end_date,
                    units=units,
                    borrower_note=form.cleaned_data.get("borrower_note", ""),
                )
                messages.success(
                    request,
                    "Exchange requested! Credits have been placed safely in escrow.",
                )
                return redirect("web:exchanges")
            except BookingRuleError as exc:
                form.add_error(None, exc.message)
    else:
        form = BookingRequestForm()

    return render(
        request,
        "web/listing_detail.html",
        {
            "listing": listing,
            "booked_ranges": booked_ranges,
            "recent_reviews": recent_reviews,
            "form": form,
            "is_owner": request.user.is_authenticated and listing.owner_id == request.user.id,
        },
    )


@login_required
def exchanges_view(request):
    tab = request.GET.get("tab", "all")
    user = request.user
    all_bookings = list(
        Booking.objects.select_related(
            "listing", "listing__owner", "borrower", "review", "review__reviewer"
        )
        .filter(Q(borrower=user) | Q(listing__owner=user))
        .distinct()
    )

    if tab == "borrowing":
        bookings = [b for b in all_bookings if b.borrower_id == user.id]
    elif tab == "lending":
        bookings = [b for b in all_bookings if b.listing.owner_id == user.id]
    else:
        bookings = all_bookings

    ledger = CreditTransaction.objects.select_related(
        "booking", "booking__listing"
    ).filter(user=user)

    steps = [
        ("requested", "Requested"),
        ("approved", "Approved"),
        ("checked_out", "Checked Out"),
        ("returned", "Returned"),
        ("completed", "Completed"),
    ]
    step_order = {key: idx for idx, (key, _) in enumerate(steps)}
    for b in bookings:
        b.is_owner = b.listing.owner_id == user.id
        b.step_index = step_order.get(b.status, -1)

    return render(
        request,
        "web/exchanges.html",
        {
            "tab": tab,
            "bookings": bookings,
            "all_count": len(all_bookings),
            "ledger": ledger,
            "steps": steps,
        },
    )


@login_required
@require_POST
def booking_action_view(request, pk, action_name):
    try:
        if action_name == "approve":
            approve_booking(booking_id=pk, actor=request.user)
            messages.success(
                request, "Booking approved! A 6-character handoff code has been generated."
            )
        elif action_name == "decline":
            decline_booking(booking_id=pk, actor=request.user)
            messages.info(request, "Booking declined and escrow credits refunded.")
        elif action_name == "cancel":
            cancel_booking(booking_id=pk, actor=request.user)
            messages.info(request, "Booking cancelled and escrow credits refunded.")
        elif action_name == "checkout":
            checkout_booking(
                booking_id=pk,
                actor=request.user,
                handoff_code=request.POST.get("handoff_code", ""),
                condition_on_checkout=request.POST.get(
                    "condition_on_checkout", "Verified in good working condition"
                ),
            )
            messages.success(request, "Handoff code verified — item is now Checked Out!")
        elif action_name == "return_item":
            return_booking(
                booking_id=pk,
                actor=request.user,
                condition_on_return=request.POST.get(
                    "condition_on_return", "Returned clean and functional"
                ),
            )
            messages.success(
                request, "Marked as returned. Awaiting steward verification."
            )
        elif action_name == "complete":
            complete_booking(booking_id=pk, actor=request.user)
            messages.success(
                request, "Exchange completed! Deposit released and Loop Credits settled."
            )
        elif action_name == "review":
            rating = int(request.POST.get("rating", 5))
            submit_booking_review(
                booking_id=pk,
                actor=request.user,
                rating=rating,
                comment=request.POST.get("comment", ""),
            )
            messages.success(request, "Thank you! Neighbor trust score updated.")
        else:
            messages.error(request, "Unknown booking action.")
    except (BookingPermissionError, BookingRuleError, ValueError) as exc:
        messages.error(request, str(exc))

    return redirect("web:exchanges")


@login_required
def share_listing_view(request):
    if request.method == "POST":
        form = ListingCreateForm(request.POST, request.FILES)
        if form.is_valid():
            listing = form.save(commit=False)
            listing.owner = request.user
            if listing.kind == Listing.Kind.SKILL:
                listing.unit_label = Listing.UnitLabel.HOUR
                listing.deposit_credits = 0
                listing.condition = Listing.Condition.NA
            else:
                listing.unit_label = Listing.UnitLabel.DAY

            keys = request.POST.getlist("spec_key")
            vals = request.POST.getlist("spec_value")
            specs = {
                k.strip(): v.strip()
                for k, v in zip(keys, vals)
                if k.strip() and v.strip()
            }
            listing.specifications = specs
            listing.save()
            messages.success(request, "Published to the EquipLoop Atelier!")
            return redirect("web:listing_detail", pk=listing.id)
    else:
        form = ListingCreateForm(initial={"neighborhood": request.user.neighborhood})

    return render(request, "web/share_listing.html", {"form": form})


def auth_view(request):
    mode = request.GET.get("mode", "login")
    next_url = request.GET.get("next") or request.POST.get("next") or "/exchanges/"
    login_form = WebLoginForm(request=request)
    register_form = WebRegisterForm()

    if request.method == "POST":
        action = request.POST.get("action", "login")
        if action == "demo":
            demo_user = User.objects.filter(email="demo@equiploop.io").first()
            if demo_user:
                login(request, demo_user)
                messages.success(
                    request, f"Signed in as {demo_user.full_name} ({demo_user.credit_balance} CR)."
                )
                return redirect(next_url)
            messages.error(request, "Demo account not found. Run seed_equiploop first.")
        elif action == "register":
            mode = "register"
            register_form = WebRegisterForm(request.POST)
            if register_form.is_valid():
                user = register_form.save()
                login(request, user)
                messages.success(
                    request, "Welcome to EquipLoop! 10 starter Loop Credits added."
                )
                return redirect(next_url)
        else:
            mode = "login"
            login_form = WebLoginForm(request=request, data=request.POST)
            if login_form.is_valid():
                login(request, login_form.user_cache)
                messages.success(request, "Welcome back to EquipLoop.")
                return redirect(next_url)

    return render(
        request,
        "web/auth.html",
        {
            "mode": mode,
            "next_url": next_url,
            "login_form": login_form,
            "register_form": register_form,
        },
    )


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have signed out.")
    return redirect("web:home")
