from rest_framework import serializers

from apps.accounts.serializers import PublicMemberSerializer
from apps.listings.models import Listing
from .models import Booking, CreditTransaction, Review


class BookingListingSummarySerializer(serializers.ModelSerializer):
    owner = PublicMemberSerializer(read_only=True)
    resolved_image = serializers.SerializerMethodField()

    class Meta:
        model = Listing
        fields = [
            "id",
            "title",
            "kind",
            "credits_per_unit",
            "unit_label",
            "deposit_credits",
            "neighborhood",
            "resolved_image",
            "owner",
        ]

    def get_resolved_image(self, obj: Listing) -> str:
        if obj.image:
            request = self.context.get("request")
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return obj.image_url


class ReviewSerializer(serializers.ModelSerializer):
    reviewer_name = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ["id", "rating", "comment", "reviewer_name", "created_at"]
        read_only_fields = ["id", "reviewer_name", "created_at"]

    def get_reviewer_name(self, obj: Review) -> str:
        return obj.reviewer.full_name or obj.reviewer.username


class BookingSerializer(serializers.ModelSerializer):
    listing_detail = BookingListingSummarySerializer(source="listing", read_only=True)
    borrower_detail = PublicMemberSerializer(source="borrower", read_only=True)
    review = ReviewSerializer(read_only=True)
    role = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            "id",
            "listing",
            "listing_detail",
            "borrower",
            "borrower_detail",
            "start_date",
            "end_date",
            "units",
            "total_credits",
            "deposit_held",
            "status",
            "handoff_code",
            "borrower_note",
            "owner_note",
            "condition_on_checkout",
            "condition_on_return",
            "review",
            "role",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "borrower",
            "total_credits",
            "deposit_held",
            "status",
            "handoff_code",
            "created_at",
            "updated_at",
        ]

    def get_role(self, obj: Booking) -> str:
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return "viewer"
        if obj.borrower_id == request.user.id:
            return "borrower"
        if obj.listing.owner_id == request.user.id:
            return "owner"
        return "viewer"


class BookingCreateSerializer(serializers.Serializer):
    listing = serializers.UUIDField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    units = serializers.IntegerField(min_value=1, max_value=30, required=False)
    borrower_note = serializers.CharField(required=False, allow_blank=True, default="")

    def validate(self, attrs):
        if attrs["end_date"] < attrs["start_date"]:
            raise serializers.ValidationError(
                {"end_date": "End date cannot be earlier than start date."}
            )
        return attrs


class CreditTransactionSerializer(serializers.ModelSerializer):
    booking_title = serializers.SerializerMethodField()

    class Meta:
        model = CreditTransaction
        fields = [
            "id",
            "booking",
            "booking_title",
            "amount",
            "tx_type",
            "description",
            "balance_after",
            "created_at",
        ]

    def get_booking_title(self, obj: CreditTransaction):
        return obj.booking.listing.title if obj.booking else None
