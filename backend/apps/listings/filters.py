import django_filters

from .models import Listing


class ListingFilter(django_filters.FilterSet):
    kind = django_filters.CharFilter(field_name="kind")
    category = django_filters.CharFilter(field_name="category__slug")
    neighborhood = django_filters.CharFilter(
        field_name="neighborhood", lookup_expr="icontains"
    )
    max_credits = django_filters.NumberFilter(
        field_name="credits_per_unit", lookup_expr="lte"
    )
    available = django_filters.BooleanFilter(field_name="is_available")
    featured = django_filters.BooleanFilter(field_name="featured")

    class Meta:
        model = Listing
        fields = [
            "kind",
            "category",
            "neighborhood",
            "max_credits",
            "available",
            "featured",
        ]
