from django.urls import path

from . import views

app_name = "web"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("listings/<uuid:pk>/", views.listing_detail_view, name="listing_detail"),
    path("exchanges/", views.exchanges_view, name="exchanges"),
    path(
        "exchanges/<uuid:pk>/<str:action_name>/",
        views.booking_action_view,
        name="booking_action",
    ),
    path("share/", views.share_listing_view, name="share_listing"),
    path("auth/", views.auth_view, name="auth"),
    path("logout/", views.logout_view, name="logout"),
]
