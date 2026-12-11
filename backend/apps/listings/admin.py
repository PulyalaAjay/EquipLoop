from django.contrib import admin

from .models import Category, Listing


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "kind", "icon")
    list_filter = ("kind",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "kind",
        "category",
        "owner",
        "credits_per_unit",
        "unit_label",
        "is_available",
        "featured",
    )
    list_filter = ("kind", "condition", "is_available", "featured", "neighborhood")
    search_fields = ("title", "description", "owner__email", "neighborhood")
