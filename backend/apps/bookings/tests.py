from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.bookings.models import Booking, CreditTransaction
from apps.listings.models import Category, Listing

User = get_user_model()


class EquipLoopWorkflowTests(APITestCase):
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
            title="Cordless Track Saw",
            description="Precision plunge cut saw",
            credits_per_unit=2,
            unit_label=Listing.UnitLabel.DAY,
            deposit_credits=3,
        )

    def test_register_grants_starter_credits_and_ledger_entry(self):
        resp = self.client.post(
            "/api/auth/register/",
            {
                "email": "newmember@equiploop.io",
                "full_name": "New Member",
                "password": "StrongPass123!",
                "neighborhood": "Indiranagar",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", resp.data)
        self.assertEqual(resp.data["user"]["credit_balance"], 10)
        self.assertTrue(
            CreditTransaction.objects.filter(
                user__email="newmember@equiploop.io",
                tx_type=CreditTransaction.TxType.WELCOME_GRANT,
            ).exists()
        )

    def test_full_lending_lifecycle_and_escrow_settlement(self):
        start = date.today() + timedelta(days=1)
        end = start + timedelta(days=1)  # 2 days -> 4 credits + 3 deposit = 7 held

        self.client.force_authenticate(user=self.borrower)
        create_resp = self.client.post(
            "/api/bookings/",
            {
                "listing": str(self.listing.id),
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "borrower_note": "Weekend shelf project",
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        booking_id = create_resp.data["id"]

        self.borrower.refresh_from_db()
        self.assertEqual(self.borrower.credit_balance, 8)  # 15 - 7

        # Owner approves -> generates 6-char handoff code
        self.client.force_authenticate(user=self.owner)
        approve_resp = self.client.post(f"/api/bookings/{booking_id}/approve/", {}, format="json")
        self.assertEqual(approve_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(approve_resp.data["status"], Booking.Status.APPROVED)
        handoff_code = approve_resp.data["handoff_code"]
        self.assertEqual(len(handoff_code), 6)

        # Overlapping booking on same tool is blocked
        other_borrower = User.objects.create_user(
            username="other",
            email="other@equiploop.io",
            password="Password123!",
            credit_balance=20,
        )
        self.client.force_authenticate(user=other_borrower)
        conflict_resp = self.client.post(
            "/api/bookings/",
            {
                "listing": str(self.listing.id),
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
            },
            format="json",
        )
        self.assertEqual(conflict_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Invalid handoff code rejected
        self.client.force_authenticate(user=self.borrower)
        bad_checkout = self.client.post(
            f"/api/bookings/{booking_id}/checkout/",
            {"handoff_code": "WRONG1"},
            format="json",
        )
        self.assertEqual(bad_checkout.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid handoff code succeeds
        good_checkout = self.client.post(
            f"/api/bookings/{booking_id}/checkout/",
            {"handoff_code": handoff_code},
            format="json",
        )
        self.assertEqual(good_checkout.status_code, status.HTTP_200_OK)
        self.assertEqual(good_checkout.data["status"], Booking.Status.CHECKED_OUT)

        # Borrower marks returned
        return_resp = self.client.post(
            f"/api/bookings/{booking_id}/return_item/",
            {"condition_on_return": "Spotless"},
            format="json",
        )
        self.assertEqual(return_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(return_resp.data["status"], Booking.Status.RETURNED)

        # Owner completes -> deposit (3) returned to borrower, usage (4) paid to owner
        self.client.force_authenticate(user=self.owner)
        complete_resp = self.client.post(f"/api/bookings/{booking_id}/complete/", {}, format="json")
        self.assertEqual(complete_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(complete_resp.data["status"], Booking.Status.COMPLETED)

        self.borrower.refresh_from_db()
        self.owner.refresh_from_db()
        self.assertEqual(self.borrower.credit_balance, 11)  # 8 + 3 deposit
        self.assertEqual(self.owner.credit_balance, 14)  # 10 + 4 earned

        # Borrower leaves review -> updates owner trust score
        self.client.force_authenticate(user=self.borrower)
        review_resp = self.client.post(
            f"/api/bookings/{booking_id}/review/",
            {"rating": 4, "comment": "Great saw!"},
            format="json",
        )
        self.assertEqual(review_resp.status_code, status.HTTP_201_CREATED)
        self.owner.refresh_from_db()
        self.assertEqual(float(self.owner.trust_score), 4.0)

    def test_cancel_refunds_escrow_credits(self):
        start = date.today() + timedelta(days=5)
        self.client.force_authenticate(user=self.borrower)
        create_resp = self.client.post(
            "/api/bookings/",
            {
                "listing": str(self.listing.id),
                "start_date": start.isoformat(),
                "end_date": start.isoformat(),
            },
            format="json",
        )
        booking_id = create_resp.data["id"]
        self.borrower.refresh_from_db()
        self.assertEqual(self.borrower.credit_balance, 10)  # 15 - (2 + 3)

        cancel_resp = self.client.post(f"/api/bookings/{booking_id}/cancel/", {}, format="json")
        self.assertEqual(cancel_resp.status_code, status.HTTP_200_OK)
        self.borrower.refresh_from_db()
        self.assertEqual(self.borrower.credit_balance, 15)
