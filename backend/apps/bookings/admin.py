from django.contrib import admin

from .models import Booking, CreditTransaction, Review


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "listing",
        "borrower",
        "start_date",
        "end_date",
        "total_credits",
        "status",
        "handoff_code",
    )
    list_filter = ("status", "start_date")
    search_fields = ("listing__title", "borrower__email", "handoff_code")


@admin.register(CreditTransaction)
class CreditTransactionAdmin(admin.ModelAdmin):
    list_display = ("user", "amount", "tx_type", "balance_after", "created_at")
    list_filter = ("tx_type",)
    search_fields = ("user__email", "description")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("booking", "reviewer", "reviewee", "rating", "created_at")
    list_filter = ("rating",)
