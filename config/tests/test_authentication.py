"""Automated authentication tests for Football Hub."""

from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from rest_framework_simplejwt.tokens import (
    AccessToken,
    RefreshToken,
)

from rest_framework_simplejwt.token_blacklist.models import (
    OutstandingToken,
    BlacklistedToken,
)


class AuthenticationTestBase(APITestCase):
    """Shared authentication test fixtures."""

    password = "FootballHub-Test-Password-2026!"

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()

        cls.regular_user = User.objects.create_user(
            username="auth_regular_user",
            email="regular@example.com",
            password=cls.password,
            first_name="Regular",
            last_name="User",
            is_staff=False,
        )

        cls.staff_user = User.objects.create_user(
            username="auth_staff_user",
            email="staff@example.com",
            password=cls.password,
            first_name="Staff",
            last_name="User",
            is_staff=True,
            is_superuser=False,
        )

        cls.inactive_user = User.objects.create_user(
            username="auth_inactive_user",
            email="inactive@example.com",
            password=cls.password,
            is_active=False,
        )

    def setUp(self):
        self.token_url = reverse(
            "authentication:token-obtain"
        )

        self.refresh_url = reverse(
            "authentication:token-refresh"
        )

        self.verify_url = reverse(
            "authentication:token-verify"
        )

        self.blacklist_url = reverse(
            "authentication:token-blacklist"
        )

        self.profile_url = reverse(
            "authentication:current-user"
        )

    def obtain_tokens(self, user=None):
        """Obtain real JWT credentials through the API."""

        if user is None:
            user = self.regular_user

        response = self.client.post(
            self.token_url,
            {
                "username": user.get_username(),
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        return response.data

    def authenticate_with_access_token(self, token):
        """Authenticate using a real bearer token."""

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token}"
        )

    def clear_authentication(self):
        """Remove bearer authentication credentials."""

        self.client.credentials()


class TokenAcquisitionTests(AuthenticationTestBase):
    """Verify token acquisition and credential validation."""

    def test_regular_user_can_obtain_token_pair(self):
        tokens = self.obtain_tokens()

        self.assertIsInstance(tokens["access"], str)
        self.assertIsInstance(tokens["refresh"], str)
        self.assertTrue(tokens["access"])
        self.assertTrue(tokens["refresh"])

        self.assertNotEqual(
            tokens["access"],
            tokens["refresh"],
        )

    def test_staff_user_can_obtain_token_pair(self):
        tokens = self.obtain_tokens(self.staff_user)

        access = AccessToken(tokens["access"])

        self.assertEqual(
            str(access["user_id"]),
            str(self.staff_user.pk),
        )

    def test_access_token_contains_correct_user_identity(self):
        tokens = self.obtain_tokens()

        access = AccessToken(tokens["access"])

        self.assertEqual(
            str(access["user_id"]),
            str(self.regular_user.pk),
        )

        self.assertEqual(
            access["token_type"],
            "access",
        )

    def test_refresh_token_contains_correct_user_identity(self):
        tokens = self.obtain_tokens()

        refresh = RefreshToken(tokens["refresh"])

        self.assertEqual(
            str(refresh["user_id"]),
            str(self.regular_user.pk),
        )

        self.assertEqual(
            refresh["token_type"],
            "refresh",
        )

    def test_token_acquisition_creates_outstanding_token(self):
        tokens = self.obtain_tokens()

        refresh = RefreshToken(tokens["refresh"])

        record = OutstandingToken.objects.get(
            jti=refresh["jti"]
        )

        self.assertEqual(
            record.user_id,
            self.regular_user.pk,
        )

        self.assertFalse(
            BlacklistedToken.objects.filter(
                token=record
            ).exists()
        )

    def test_invalid_password_is_rejected(self):
        response = self.client.post(
            self.token_url,
            {
                "username": self.regular_user.username,
                "password": "incorrect-password",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)

    def test_unknown_username_is_rejected(self):
        response = self.client.post(
            self.token_url,
            {
                "username": "nonexistent_auth_user",
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)

    def test_inactive_user_cannot_obtain_tokens(self):
        response = self.client.post(
            self.token_url,
            {
                "username": self.inactive_user.username,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)

    def test_missing_username_is_rejected(self):
        response = self.client.post(
            self.token_url,
            {"password": self.password},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("username", response.data)

    def test_missing_password_is_rejected(self):
        response = self.client.post(
            self.token_url,
            {"username": self.regular_user.username},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("password", response.data)

    def test_empty_credentials_are_rejected(self):
        response = self.client.post(
            self.token_url,
            {
                "username": "",
                "password": "",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)

    def test_failed_login_does_not_create_token_records(self):
        outstanding_before = OutstandingToken.objects.count()
        blacklisted_before = BlacklistedToken.objects.count()

        response = self.client.post(
            self.token_url,
            {
                "username": self.regular_user.username,
                "password": "incorrect-password",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.assertEqual(
            OutstandingToken.objects.count(),
            outstanding_before,
        )

        self.assertEqual(
            BlacklistedToken.objects.count(),
            blacklisted_before,
        )


class AccessTokenAuthenticationTests(AuthenticationTestBase):
    """Verify bearer authentication and JWT security."""

    def test_valid_regular_user_access_token(self):
        tokens = self.obtain_tokens()

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.regular_user.pk,
        )

        self.assertFalse(response.data["is_staff"])

    def test_valid_staff_access_token(self):
        tokens = self.obtain_tokens(self.staff_user)

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.staff_user.pk,
        )

        self.assertTrue(response.data["is_staff"])

    def test_missing_authorization_header_is_rejected(self):
        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_malformed_access_token_is_rejected(self):
        self.authenticate_with_access_token(
            "invalid-access-token"
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_expired_access_token_is_rejected(self):
        from datetime import timedelta

        tokens = self.obtain_tokens()

        access = AccessToken(tokens["access"])

        access.set_exp(
            lifetime=timedelta(minutes=-1)
        )

        self.authenticate_with_access_token(
            str(access)
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_tampered_token_signature_is_rejected(self):
        tokens = self.obtain_tokens()

        header, payload, signature = (
            tokens["access"].split(".")
        )

        replacement = (
            "A" if signature[0] != "A" else "B"
        )

        tampered_signature = (
            replacement + signature[1:]
        )

        tampered_token = ".".join([
            header,
            payload,
            tampered_signature,
        ])

        self.authenticate_with_access_token(
            tampered_token
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_refresh_token_cannot_authenticate_as_access(self):
        tokens = self.obtain_tokens()

        self.authenticate_with_access_token(
            tokens["refresh"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_unsupported_authorization_scheme_is_rejected(self):
        tokens = self.obtain_tokens()

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f"Token {tokens['access']}"
            )
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_bearer_header_without_token_is_rejected(self):
        self.client.credentials(
            HTTP_AUTHORIZATION="Bearer"
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_bearer_header_with_extra_values_is_rejected(self):
        tokens = self.obtain_tokens()

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f"Bearer {tokens['access']} extra"
            )
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_token_for_deactivated_user_is_rejected(self):
        tokens = self.obtain_tokens()

        self.regular_user.is_active = False

        self.regular_user.save(
            update_fields=["is_active"]
        )

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_token_for_deleted_user_is_rejected(self):
        tokens = self.obtain_tokens()

        self.regular_user.delete()

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_access_token_lifetime_is_fifteen_minutes(self):
        from unittest.mock import patch

        from django.utils import timezone
        from rest_framework_simplejwt.settings import api_settings

        self.assertEqual(
            api_settings.ACCESS_TOKEN_LIFETIME.total_seconds(),
            15 * 60,
        )

        issued_at = timezone.now()

        with patch(
            "rest_framework_simplejwt.tokens.aware_utcnow",
            return_value=issued_at,
        ):
            tokens = self.obtain_tokens()

        access = AccessToken(tokens["access"])

        self.assertEqual(
            access["exp"] - access["iat"],
            15 * 60,
        )

    def test_refresh_token_lifetime_is_seven_days(self):
        from rest_framework_simplejwt.settings import api_settings

        self.assertEqual(
            api_settings.REFRESH_TOKEN_LIFETIME.total_seconds(),
            7 * 24 * 60 * 60,
        )

        tokens = self.obtain_tokens()

        refresh = RefreshToken(tokens["refresh"])

        self.assertEqual(
            refresh["exp"] - refresh["iat"],
            7 * 24 * 60 * 60,
        )

    def test_separate_access_tokens_have_unique_identifiers(self):
        first = self.obtain_tokens()
        second = self.obtain_tokens()

        first_access = AccessToken(first["access"])
        second_access = AccessToken(second["access"])

        self.assertNotEqual(
            first_access["jti"],
            second_access["jti"],
        )

    def test_separate_refresh_tokens_have_unique_identifiers(self):
        first = self.obtain_tokens()
        second = self.obtain_tokens()

        first_refresh = RefreshToken(first["refresh"])
        second_refresh = RefreshToken(second["refresh"])

        self.assertNotEqual(
            first_refresh["jti"],
            second_refresh["jti"],
        )


class TokenVerificationTests(AuthenticationTestBase):
    """Verify the JWT token verification endpoint."""

    def verify_token(self, token):
        return self.client.post(
            self.verify_url,
            {"token": token},
            format="json",
        )

    def test_valid_access_token_can_be_verified(self):
        tokens = self.obtain_tokens()

        response = self.verify_token(tokens["access"])

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_valid_refresh_token_can_be_verified(self):
        tokens = self.obtain_tokens()

        response = self.verify_token(tokens["refresh"])

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_malformed_token_verification_is_rejected(self):
        response = self.verify_token("invalid-token")

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_expired_token_verification_is_rejected(self):
        from datetime import timedelta

        tokens = self.obtain_tokens()

        access = AccessToken(tokens["access"])

        access.set_exp(
            lifetime=timedelta(minutes=-1)
        )

        response = self.verify_token(str(access))

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_tampered_token_verification_is_rejected(self):
        tokens = self.obtain_tokens()

        header, payload, signature = (
            tokens["access"].split(".")
        )

        replacement = (
            "A" if signature[0] != "A" else "B"
        )

        tampered = ".".join([
            header,
            payload,
            replacement + signature[1:],
        ])

        response = self.verify_token(tampered)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_missing_token_field_is_rejected(self):
        response = self.client.post(
            self.verify_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("token", response.data)

    def test_empty_token_field_is_rejected(self):
        response = self.verify_token("")

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_verification_does_not_create_token_records(self):
        tokens = self.obtain_tokens()

        outstanding_before = OutstandingToken.objects.count()
        blacklisted_before = BlacklistedToken.objects.count()

        for token in tokens.values():
            response = self.verify_token(token)

            self.assertEqual(
                response.status_code,
                status.HTTP_200_OK,
            )

        self.assertEqual(
            OutstandingToken.objects.count(),
            outstanding_before,
        )

        self.assertEqual(
            BlacklistedToken.objects.count(),
            blacklisted_before,
        )


class RefreshTokenTests(AuthenticationTestBase):
    """Verify refresh token rotation and security."""

    def refresh_token(self, token):
        return self.client.post(
            self.refresh_url,
            {"refresh": token},
            format="json",
        )

    def test_valid_refresh_token_returns_new_token_pair(self):
        tokens = self.obtain_tokens()

        response = self.refresh_token(tokens["refresh"])

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        self.assertNotEqual(
            tokens["access"],
            response.data["access"],
        )

        self.assertNotEqual(
            tokens["refresh"],
            response.data["refresh"],
        )

    def test_rotated_refresh_token_has_new_identifier(self):
        tokens = self.obtain_tokens()

        original = RefreshToken(tokens["refresh"])

        response = self.refresh_token(tokens["refresh"])

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        rotated = RefreshToken(response.data["refresh"])

        self.assertNotEqual(
            original["jti"],
            rotated["jti"],
        )

        self.assertEqual(
            original["user_id"],
            rotated["user_id"],
        )

    def test_original_refresh_token_is_blacklisted(self):
        tokens = self.obtain_tokens()

        original = RefreshToken(tokens["refresh"])

        response = self.refresh_token(tokens["refresh"])

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            BlacklistedToken.objects.filter(
                token__jti=original["jti"]
            ).exists()
        )

    def test_rotated_refresh_token_is_persisted(self):
        tokens = self.obtain_tokens()

        response = self.refresh_token(tokens["refresh"])

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        rotated = RefreshToken(response.data["refresh"])

        record = OutstandingToken.objects.get(
            jti=rotated["jti"]
        )

        self.assertEqual(
            record.user_id,
            self.regular_user.pk,
        )

        self.assertFalse(
            BlacklistedToken.objects.filter(
                token=record
            ).exists()
        )

    def test_original_refresh_token_cannot_be_reused(self):
        tokens = self.obtain_tokens()

        first = self.refresh_token(tokens["refresh"])

        self.assertEqual(
            first.status_code,
            status.HTTP_200_OK,
        )

        second = self.refresh_token(tokens["refresh"])

        self.assertEqual(
            second.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_new_access_token_authenticates_correct_user(self):
        tokens = self.obtain_tokens()

        response = self.refresh_token(tokens["refresh"])

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.authenticate_with_access_token(
            response.data["access"]
        )

        profile = self.client.get(self.profile_url)

        self.assertEqual(
            profile.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            profile.data["id"],
            self.regular_user.pk,
        )

    def test_rotated_refresh_token_can_be_refreshed_again(self):
        tokens = self.obtain_tokens()

        first = self.refresh_token(tokens["refresh"])

        self.assertEqual(
            first.status_code,
            status.HTTP_200_OK,
        )

        second = self.refresh_token(first.data["refresh"])

        self.assertEqual(
            second.status_code,
            status.HTTP_200_OK,
        )

        self.assertNotEqual(
            first.data["refresh"],
            second.data["refresh"],
        )

    def test_malformed_refresh_token_is_rejected(self):
        response = self.refresh_token(
            "invalid-refresh-token"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_expired_refresh_token_is_rejected(self):
        from datetime import timedelta

        tokens = self.obtain_tokens()

        refresh = RefreshToken(tokens["refresh"])

        refresh.set_exp(
            lifetime=timedelta(minutes=-1)
        )

        response = self.refresh_token(str(refresh))

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_access_token_cannot_be_used_as_refresh_token(self):
        tokens = self.obtain_tokens()

        response = self.refresh_token(tokens["access"])

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_missing_refresh_field_is_rejected(self):
        response = self.client.post(
            self.refresh_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("refresh", response.data)

    def test_empty_refresh_field_is_rejected(self):
        response = self.refresh_token("")

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )


class TokenBlacklistingTests(AuthenticationTestBase):
    """Verify explicit refresh token revocation."""

    def blacklist_token(self, token):
        return self.client.post(
            self.blacklist_url,
            {"refresh": token},
            format="json",
        )

    def test_valid_refresh_token_can_be_blacklisted(self):
        tokens = self.obtain_tokens()

        refresh = RefreshToken(tokens["refresh"])

        response = self.blacklist_token(tokens["refresh"])

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            BlacklistedToken.objects.filter(
                token__jti=refresh["jti"]
            ).exists()
        )

    def test_blacklisted_refresh_token_cannot_be_reused(self):
        tokens = self.obtain_tokens()

        response = self.blacklist_token(tokens["refresh"])

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        response = self.client.post(
            self.refresh_url,
            {"refresh": tokens["refresh"]},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_existing_access_token_remains_valid_after_revocation(self):
        tokens = self.obtain_tokens()

        response = self.blacklist_token(tokens["refresh"])

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.regular_user.pk,
        )

    def test_blacklisted_refresh_token_fails_verification(self):
        tokens = self.obtain_tokens()

        response = self.blacklist_token(tokens["refresh"])

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        response = self.client.post(
            self.verify_url,
            {"token": tokens["refresh"]},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )


        self.assertIn(
            "blacklisted",
            str(response.data).lower(),
        )

    def test_malformed_token_blacklisting_is_rejected(self):
        response = self.blacklist_token("invalid-token")

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_access_token_cannot_be_blacklisted_as_refresh(self):
        tokens = self.obtain_tokens()

        response = self.blacklist_token(tokens["access"])

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_missing_blacklist_refresh_field_is_rejected(self):
        response = self.client.post(
            self.blacklist_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_empty_blacklist_refresh_field_is_rejected(self):
        response = self.blacklist_token("")

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_blacklisting_one_refresh_preserves_other_refresh(self):
        first = self.obtain_tokens()
        second = self.obtain_tokens()

        response = self.blacklist_token(first["refresh"])

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        response = self.client.post(
            self.refresh_url,
            {"refresh": second["refresh"]},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )


class CurrentUserProfileTests(AuthenticationTestBase):
    """Verify current-user profile access and isolation."""

    def test_anonymous_profile_access_is_denied(self):
        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_regular_user_receives_own_profile(self):
        tokens = self.obtain_tokens()

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data, {
            "id": self.regular_user.pk,
            "username": self.regular_user.username,
            "email": self.regular_user.email,
            "first_name": self.regular_user.first_name,
            "last_name": self.regular_user.last_name,
            "is_staff": False,
        })

    def test_staff_user_receives_own_profile(self):
        tokens = self.obtain_tokens(self.staff_user)

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data, {
            "id": self.staff_user.pk,
            "username": self.staff_user.username,
            "email": self.staff_user.email,
            "first_name": self.staff_user.first_name,
            "last_name": self.staff_user.last_name,
            "is_staff": True,
        })

    def test_profile_query_parameter_cannot_select_other_user(self):
        tokens = self.obtain_tokens()

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(
            self.profile_url,
            {"user_id": self.staff_user.pk},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.regular_user.pk,
        )

        self.assertNotEqual(
            response.data["id"],
            self.staff_user.pk,
        )

    def test_profile_reflects_updated_account_information(self):
        tokens = self.obtain_tokens()

        self.regular_user.first_name = "Updated"

        self.regular_user.save(
            update_fields=["first_name"]
        )

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["first_name"],
            "Updated",
        )

    def test_profile_reflects_current_staff_status(self):
        tokens = self.obtain_tokens(self.staff_user)

        self.staff_user.is_staff = False

        self.staff_user.save(
            update_fields=["is_staff"]
        )

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertFalse(response.data["is_staff"])

    def test_profile_rejects_unsupported_write_methods(self):
        tokens = self.obtain_tokens()

        self.authenticate_with_access_token(
            tokens["access"]
        )

        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                request = getattr(self.client, method)

                response = request(
                    self.profile_url,
                    {"first_name": "Unauthorized"},
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_405_METHOD_NOT_ALLOWED,
                )

    def test_profile_write_attempts_preserve_account_data(self):
        tokens = self.obtain_tokens()

        original_name = self.regular_user.first_name
        original_email = self.regular_user.email

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.patch(
            self.profile_url,
            {
                "first_name": "Unauthorized",
                "email": "changed@example.com",
                "is_staff": True,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        self.regular_user.refresh_from_db()

        self.assertEqual(
            self.regular_user.first_name,
            original_name,
        )

        self.assertEqual(
            self.regular_user.email,
            original_email,
        )

        self.assertFalse(self.regular_user.is_staff)


class SessionAuthenticationTests(AuthenticationTestBase):
    """Verify session compatibility and authentication precedence."""

    def test_regular_user_session_can_access_profile(self):
        self.client.force_login(self.regular_user)

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.regular_user.pk,
        )

        self.assertFalse(response.data["is_staff"])

    def test_staff_user_session_can_access_profile(self):
        self.client.force_login(self.staff_user)

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.staff_user.pk,
        )

        self.assertTrue(response.data["is_staff"])

    def test_session_logout_removes_profile_access(self):
        self.client.force_login(self.regular_user)

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.client.logout()

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_session_authentication_does_not_issue_jwt_tokens(self):
        outstanding_before = OutstandingToken.objects.count()
        blacklisted_before = BlacklistedToken.objects.count()

        self.client.force_login(self.regular_user)

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            OutstandingToken.objects.count(),
            outstanding_before,
        )

        self.assertEqual(
            BlacklistedToken.objects.count(),
            blacklisted_before,
        )

    def test_valid_jwt_takes_precedence_over_session(self):
        tokens = self.obtain_tokens()

        self.client.force_login(self.staff_user)

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.regular_user.pk,
        )

        self.assertFalse(response.data["is_staff"])

    def test_invalid_jwt_does_not_fall_back_to_valid_session(self):
        self.client.force_login(self.regular_user)

        self.authenticate_with_access_token(
            "invalid-access-token"
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )


class SensitiveInformationExposureTests(AuthenticationTestBase):
    """Verify authentication response data minimisation."""

    sensitive_fields = {
        "password",
        "password_hash",
        "secret_key",
        "signing_key",
        "is_superuser",
        "groups",
        "user_permissions",
        "last_login",
        "date_joined",
    }

    def test_regular_profile_excludes_sensitive_fields(self):
        tokens = self.obtain_tokens()

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            self.sensitive_fields.isdisjoint(
                response.data.keys()
            )
        )

        self.assertNotIn(
            self.regular_user.password,
            str(response.data),
        )

    def test_staff_profile_excludes_sensitive_fields(self):
        tokens = self.obtain_tokens(self.staff_user)

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(
            self.sensitive_fields.isdisjoint(
                response.data.keys()
            )
        )

        self.assertNotIn(
            self.staff_user.password,
            str(response.data),
        )

    def test_access_token_excludes_sensitive_account_claims(self):
        tokens = self.obtain_tokens()

        access = AccessToken(tokens["access"])

        excluded = self.sensitive_fields | {
            "email",
            "username",
            "first_name",
            "last_name",
            "is_staff",
        }

        self.assertTrue(
            excluded.isdisjoint(access.payload.keys())
        )

    def test_refresh_token_excludes_sensitive_account_claims(self):
        tokens = self.obtain_tokens()

        refresh = RefreshToken(tokens["refresh"])

        excluded = self.sensitive_fields | {
            "email",
            "username",
            "first_name",
            "last_name",
            "is_staff",
        }

        self.assertTrue(
            excluded.isdisjoint(refresh.payload.keys())
        )

    def test_token_acquisition_returns_only_token_pair(self):
        tokens = self.obtain_tokens()

        self.assertEqual(
            set(tokens.keys()),
            {"access", "refresh"},
        )

    def test_profile_does_not_return_authentication_tokens(self):
        tokens = self.obtain_tokens()

        self.authenticate_with_access_token(
            tokens["access"]
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)

        self.assertNotIn(
            tokens["access"],
            str(response.data),
        )

        self.assertNotIn(
            tokens["refresh"],
            str(response.data),
        )
