from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        "email",
        "full_name",
        "neighborhood",
        "credit_balance",
        "trust_score",
        "verified_neighbor",
        "is_staff",
    )
    list_filter = ("verified_neighbor", "neighborhood", "city", "is_staff")
    search_fields = ("email", "full_name", "neighborhood")
    ordering = ("-date_joined",)
    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "EquipLoop Profile",
            {
                "fields": (
                    "full_name",
                    "neighborhood",
                    "city",
                    "bio",
                    "avatar_url",
                    "credit_balance",
                    "trust_score",
                    "completed_exchanges",
                    "verified_neighbor",
                )
            },
        ),
    )
