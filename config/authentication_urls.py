from django.urls import path

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
    TokenBlacklistView,
)

from config.authentication_views import CurrentUserView


app_name = "authentication"

urlpatterns = [
    path(
        "token/",
        TokenObtainPairView.as_view(),
        name="token-obtain",
    ),
    path(
        "token/refresh/",
        TokenRefreshView.as_view(),
        name="token-refresh",
    ),
    path(
        "token/verify/",
        TokenVerifyView.as_view(),
        name="token-verify",
    ),
    path(
        "token/blacklist/",
        TokenBlacklistView.as_view(),
        name="token-blacklist",
    ),
    path(
        "me/",
        CurrentUserView.as_view(),
        name="current-user",
    ),
]
