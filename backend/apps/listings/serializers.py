from rest_framework import serializers

from apps.accounts.serializers import PublicMemberSerializer
from .models import Category, Listing


class CategorySerializer(serializers.ModelSerializer):
    listing_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "kind", "icon", "description", "listing_count"]


class ListingSerializer(serializers.ModelSerializer):
    owner = PublicMemberSerializer(read_only=True)
    category_detail = CategorySerializer(source="category", read_only=True)
    resolved_image = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()

    class Meta:
        model = Listing
        fields = [
            "id",
            "owner",
            "category",
            "category_detail",
            "kind",
            "title",
            "slug",
            "subtitle",
            "description",
            "condition",
            "credits_per_unit",
            "unit_label",
            "deposit_credits",
            "neighborhood",
            "city",
            "image",
            "image_url",
            "resolved_image",
            "safety_notes",
            "specifications",
            "is_available",
            "featured",
            "times_shared",
            "average_rating",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "owner", "slug", "times_shared", "created_at", "updated_at"]

    def get_resolved_image(self, obj: Listing) -> str:
        if obj.image:
            request = self.context.get("request")
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return obj.image_url

    def get_average_rating(self, obj: Listing):
        reviews = [
            b.review.rating
            for b in obj.bookings.all()
            if hasattr(b, "review") and b.review is not None
        ]
        if not reviews:
            return None
        return round(sum(reviews) / len(reviews), 2)


class ListingDetailSerializer(ListingSerializer):
    booked_ranges = serializers.SerializerMethodField()
    recent_reviews = serializers.SerializerMethodField()

    class Meta(ListingSerializer.Meta):
        fields = ListingSerializer.Meta.fields + ["booked_ranges", "recent_reviews"]

    def get_booked_ranges(self, obj: Listing):
        active_statuses = ["approved", "checked_out", "returned"]
        bookings = obj.bookings.filter(status__in=active_statuses).order_by("start_date")
        return [
            {
                "start_date": b.start_date.isoformat(),
                "end_date": b.end_date.isoformat(),
                "status": b.status,
            }
            for b in bookings
        ]

    def get_recent_reviews(self, obj: Listing):
        reviewed = (
            obj.bookings.filter(review__isnull=False)
            .select_related("review", "review__reviewer")
            .order_by("-review__created_at")[:5]
        )
        return [
            {
                "id": b.review.id,
                "rating": b.review.rating,
                "comment": b.review.comment,
                "reviewer_name": b.review.reviewer.full_name or b.review.reviewer.username,
                "created_at": b.review.created_at.isoformat(),
            }
            for b in reviewed
        ]
