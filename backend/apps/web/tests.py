from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.bookings.models import Booking, CreditTransaction
from apps.listings.models import Category, Listing

User = get_user_model()


class PureDjangoWebTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="Precision Power Tools",
            slug="precision-power-tools",
            kind="tool",
        )
        self.owner = User.objects.create_user(
            username="owner",
            email="owner@equiploop.io",
            password="Password123!",
            full_name="Owner One",
            credit_balance=10,
        )
        self.borrower = User.objects.create_user(
            username="borrower",
            email="borrower@equiploop.io",
            password="Password123!",
            full_name="Borrower One",
            credit_balance=15,
        )
        self.listing = Listing.objects.create(
            owner=self.owner,
            category=self.category,
            kind=Listing.Kind.TOOL,
            title="Festool Track Saw",
            description="Precision plunge cut saw",
            credits_per_unit=2,
            unit_label=Listing.UnitLabel.DAY,
            deposit_credits=3,
        )

    def test_home_page_and_filters_render(self):
        resp = self.client.get(reverse("web:home"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Festool Track Saw")

        skill_resp = self.client.get(reverse("web:home"), {"kind": "skill"})
        self.assertEqual(skill_resp.status_code, 200)
        self.assertNotContains(skill_resp, "Festool Track Saw")

    def test_web_register_grants_credits_and_logs_in(self):
        resp = self.client.post(
            reverse("web:auth"),
            {
                "action": "register",
                "full_name": "Rhea Nair",
                "neighborhood": "Indiranagar",
                "email": "rhea@equiploop.io",
                "password": "Password123!",
                "next": "/exchanges/",
            },
        )
        self.assertRedirects(resp, "/exchanges/")
        user = User.objects.get(email="rhea@equiploop.io")
        self.assertEqual(user.credit_balance, 10)
        self.assertTrue(
            CreditTransaction.objects.filter(
                user=user, tx_type=CreditTransaction.TxType.WELCOME_GRANT
            ).exists()
        )

    def test_web_booking_and_action_lifecycle(self):
        self.client.force_login(self.borrower)
        start = date.today() + timedelta(days=1)
        end = start + timedelta(days=1)

        book_resp = self.client.post(
            reverse("web:listing_detail", args=[self.listing.id]),
            {
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "borrower_note": "Building oak shelves",
            },
        )
        self.assertRedirects(book_resp, reverse("web:exchanges"))
        booking = Booking.objects.get(listing=self.listing, borrower=self.borrower)

        self.borrower.refresh_from_db()
        self.assertEqual(self.borrower.credit_balance, 8)  # 15 - (4 + 3)

        # Owner approves
        self.client.force_login(self.owner)
        self.client.post(
            reverse("web:booking_action", args=[booking.id, "approve"])
        )
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.APPROVED)

        # Borrower checks out with handoff code
        self.client.force_login(self.borrower)
        self.client.post(
            reverse("web:booking_action", args=[booking.id, "checkout"]),
            {"handoff_code": booking.handoff_code},
        )
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.CHECKED_OUT)

        # Owner completes
        self.client.force_login(self.owner)
        self.client.post(
            reverse("web:booking_action", args=[booking.id, "complete"])
        )
        self.borrower.refresh_from_db()
        self.owner.refresh_from_db()
        self.assertEqual(self.borrower.credit_balance, 11)
        self.assertEqual(self.owner.credit_balance, 14)

    def test_share_listing_creates_item(self):
        self.client.force_login(self.owner)
        resp = self.client.post(
            reverse("web:share_listing"),
            {
                "kind": "tool",
                "category": self.category.id,
                "neighborhood": "Indiranagar",
                "title": "Mitutoyo Digital Caliper",
                "subtitle": "150mm Stainless Precision",
                "description": "Calibrated digital caliper in protective case.",
                "credits_per_unit": 1,
                "deposit_credits": 2,
                "condition": "mint",
                "spec_key": ["Range"],
                "spec_value": ["0-150mm"],
            },
        )
        created = Listing.objects.get(title="Mitutoyo Digital Caliper")
        self.assertRedirects(
            resp, reverse("web:listing_detail", args=[created.id])
        )
        self.assertEqual(created.specifications, {"Range": "0-150mm"})
