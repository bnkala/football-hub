"""Shared authentication helpers for backend tests."""

from uuid import uuid4

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient


def create_staff_user():
    """Create a staff user in the test database."""

    identifier = uuid4().hex

    return get_user_model().objects.create_user(
        username=f"test_staff_{identifier}",
        email=f"staff_{identifier}@example.com",
        is_staff=True,
        is_superuser=False,
    )


def staff_api_client(user=None, **kwargs):
    """Return a staff-authenticated API test client."""

    if user is None:
        user = create_staff_user()

    if not user.is_authenticated or not user.is_staff:
        raise ValueError(
            "An authenticated staff user is required."
        )

    if not user.is_active:
        raise ValueError(
            "An active staff user is required."
        )

    client = APIClient(**kwargs)
    client.force_authenticate(user=user)

    return client
