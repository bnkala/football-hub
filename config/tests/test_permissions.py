"""Automated authorization tests for Football Hub."""

from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser
from django.test import SimpleTestCase

from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from leagues.models import League
from clubs.models import Club
from players.models import Player
from managers.models import Manager
from stadiums.models import Stadium
from fixtures.models import Match
from competitions.models import (
    Competition,
    Season,
    CompetitionEntry,
    CompetitionGroup,
    KnockoutRound,
    KnockoutTie,
)

from config.permissions import IsStaffOrReadOnly


from config.tests.authorization_helpers import (
    KnockoutProgressionMixin,
    ResourceMutationMixin,
)


class PermissionClassTests(SimpleTestCase):
    """Verify the reusable football resource permission."""

    safe_methods = ("GET", "HEAD", "OPTIONS")

    write_methods = (
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
    )

    def setUp(self):
        self.permission = IsStaffOrReadOnly()

        self.anonymous = AnonymousUser()

        self.regular = SimpleNamespace(
            is_authenticated=True,
            is_staff=False,
        )

        self.staff = SimpleNamespace(
            is_authenticated=True,
            is_staff=True,
        )

    def assert_permission(self, user, method, expected):
        request = SimpleNamespace(
            user=user,
            method=method,
        )

        result = self.permission.has_permission(
            request,
            view=None,
        )

        self.assertIs(result, expected)

    def test_anonymous_safe_methods_are_allowed(self):
        for method in self.safe_methods:
            with self.subTest(method=method):
                self.assert_permission(
                    self.anonymous, method, True
                )

    def test_regular_user_safe_methods_are_allowed(self):
        for method in self.safe_methods:
            with self.subTest(method=method):
                self.assert_permission(
                    self.regular, method, True
                )

    def test_staff_safe_methods_are_allowed(self):
        for method in self.safe_methods:
            with self.subTest(method=method):
                self.assert_permission(
                    self.staff, method, True
                )

    def test_anonymous_write_methods_are_denied(self):
        for method in self.write_methods:
            with self.subTest(method=method):
                self.assert_permission(
                    self.anonymous, method, False
                )

    def test_regular_user_write_methods_are_denied(self):
        for method in self.write_methods:
            with self.subTest(method=method):
                self.assert_permission(
                    self.regular, method, False
                )

    def test_staff_write_methods_are_allowed(self):
        for method in self.write_methods:
            with self.subTest(method=method):
                self.assert_permission(
                    self.staff, method, True
                )

    def test_missing_user_cannot_write(self):
        for method in self.write_methods:
            with self.subTest(method=method):
                self.assert_permission(
                    None, method, False
                )

    def test_unauthenticated_staff_flag_cannot_grant_access(self):
        user = SimpleNamespace(
            is_authenticated=False,
            is_staff=True,
        )

        for method in self.write_methods:
            with self.subTest(method=method):
                self.assert_permission(
                    user, method, False
                )

    def test_permission_denial_message(self):
        self.assertEqual(
            self.permission.message,
            "Only staff users may modify football records.",
        )


class AuthorizationTestBase(APITestCase):
    """Shared football records and users for authorization tests."""

    password = "FootballHub-Authorization-Test-2026!"

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()

        cls.regular_user = User.objects.create_user(
            username="authorization_regular_user",
            email="authorization_regular@example.com",
            password=cls.password,
            is_staff=False,
        )

        cls.staff_user = User.objects.create_user(
            username="authorization_staff_user",
            email="authorization_staff@example.com",
            password=cls.password,
            is_staff=True,
            is_superuser=False,
        )

        cls.league = League.objects.create(
            name="Premier League",
            country="England",
            code="EPL",
            founded=1992,
        )

        cls.liverpool = Club.objects.create(
            name="Liverpool",
            short_name="LIV",
            league=cls.league,
            city="Liverpool",
            founded=1892,
            stadium_name="Anfield",
        )

        cls.arsenal = Club.objects.create(
            name="Arsenal",
            short_name="ARS",
            league=cls.league,
            city="London",
            founded=1886,
            stadium_name="Emirates Stadium",
        )

        cls.chelsea = Club.objects.create(
            name="Chelsea",
            short_name="CHE",
            league=cls.league,
            city="London",
            stadium_name="Stamford Bridge",
        )

        cls.player = Player.objects.create(
            first_name="Test",
            last_name="Player",
            date_of_birth=date(1998, 5, 15),
            nationality="English",
            club=cls.liverpool,
            position="MID",
            shirt_number=8,
        )

        cls.manager = Manager.objects.create(
            first_name="Test",
            last_name="Manager",
            nationality="Dutch",
            date_of_birth=date(1978, 9, 17),
            appointed_date=date(2024, 6, 1),
            club=cls.liverpool,
        )

        cls.stadium = Stadium.objects.create(
            name="Anfield",
            city="Liverpool",
            capacity=61276,
            opened=1884,
            club=cls.liverpool,
        )

        cls.competition = Competition.objects.create(
            name="Premier League",
            country="England",
            confederation="UEFA",
            competition_type="LEAGUE",
            founded=1992,
        )

        cls.season = Season.objects.create(
            competition=cls.competition,
            name="2026/27",
            start_date=date(2026, 8, 15),
            end_date=date(2027, 5, 23),
            is_current=True,
        )

        cls.entry = CompetitionEntry.objects.create(
            season=cls.season,
            club=cls.liverpool,
        )

        CompetitionEntry.objects.create(
            season=cls.season,
            club=cls.arsenal,
        )

        cls.fixture = Match.objects.create(
            league=cls.league,
            season=cls.season,
            home_club=cls.liverpool,
            away_club=cls.arsenal,
            kickoff=timezone.now() + timedelta(days=7),
            status=Match.MatchStatus.SCHEDULED,
            matchweek=1,
        )

        cls.cup = Competition.objects.create(
            name="UEFA Champions League",
            confederation="UEFA",
            competition_type="CONTINENTAL_CUP",
            founded=1955,
        )

        cls.cup_season = Season.objects.create(
            competition=cls.cup,
            name="2026/27",
            start_date=date(2026, 7, 1),
            end_date=date(2027, 6, 30),
            is_current=True,
        )

        cls.group = CompetitionGroup.objects.create(
            season=cls.cup_season,
            name="Group A",
        )

        for club in (cls.liverpool, cls.arsenal):
            CompetitionEntry.objects.create(
                season=cls.cup_season,
                club=club,
                group=cls.group,
            )

        cls.knockout_round = KnockoutRound.objects.create(
            season=cls.cup_season,
            name="ROUND_OF_16",
            order=1,
            tie_format="SINGLE_LEG",
        )

        cls.knockout_tie = KnockoutTie.objects.create(
            knockout_round=cls.knockout_round,
            home_club=cls.liverpool,
            away_club=cls.arsenal,
        )

    def setUp(self):
        self.resources = {
            "league": self.league,
            "club": self.liverpool,
            "player": self.player,
            "manager": self.manager,
            "stadium": self.stadium,
            "fixture": self.fixture,
            "competition": self.competition,
            "season": self.season,
            "competition-entry": self.entry,
            "competition-group": self.group,
            "knockout-round": self.knockout_round,
        }

        self.token_url = reverse(
            "authentication:token-obtain"
        )

    def list_url(self, basename):
        return reverse(f"{basename}-list")

    def detail_url(self, basename):
        return reverse(
            f"{basename}-detail",
            kwargs={"pk": self.resources[basename].pk},
        )

    def authenticate_as(self, user):
        self.client.credentials()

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

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f"Bearer {response.data['access']}"
            )
        )

        return response.data

    def clear_authentication(self):
        self.client.credentials()


class AuthorizationFixtureTests(AuthorizationTestBase):
    """Verify shared authorization test infrastructure."""

    def test_all_eleven_resources_are_available(self):
        self.assertEqual(len(self.resources), 11)

        for basename, instance in self.resources.items():
            with self.subTest(resource=basename):
                self.assertTrue(
                    type(instance).objects.filter(
                        pk=instance.pk
                    ).exists()
                )

    def test_all_resource_urls_resolve(self):
        from django.urls import resolve

        for basename in self.resources:
            with self.subTest(resource=basename):
                self.assertEqual(
                    resolve(self.list_url(basename)).url_name,
                    f"{basename}-list",
                )

                self.assertEqual(
                    resolve(self.detail_url(basename)).url_name,
                    f"{basename}-detail",
                )

    def test_regular_user_has_no_staff_privileges(self):
        self.assertTrue(self.regular_user.is_active)
        self.assertFalse(self.regular_user.is_staff)
        self.assertFalse(self.regular_user.is_superuser)

    def test_staff_user_is_not_a_superuser(self):
        self.assertTrue(self.staff_user.is_active)
        self.assertTrue(self.staff_user.is_staff)
        self.assertFalse(self.staff_user.is_superuser)

    def test_regular_user_jwt_authentication(self):
        self.authenticate_as(self.regular_user)

        response = self.client.get(
            reverse("authentication:current-user")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.regular_user.pk,
        )

        self.assertFalse(response.data["is_staff"])

    def test_staff_user_jwt_authentication(self):
        self.authenticate_as(self.staff_user)

        response = self.client.get(
            reverse("authentication:current-user")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.staff_user.pk,
        )

        self.assertTrue(response.data["is_staff"])


class PublicReadTestBase(AuthorizationTestBase):
    """Reusable assertions for public football resource access."""

    def assert_list_access(self):
        for basename, instance in self.resources.items():
            with self.subTest(resource=basename):
                response = self.client.get(
                    self.list_url(basename)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK,
                    response.data,
                )

                records = response.data

                if isinstance(records, dict):
                    records = records["results"]

                self.assertIn(
                    instance.pk,
                    [record["id"] for record in records],
                )

    def assert_detail_access(self):
        for basename, instance in self.resources.items():
            with self.subTest(resource=basename):
                response = self.client.get(
                    self.detail_url(basename)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK,
                    response.data,
                )

                self.assertEqual(
                    response.data["id"],
                    instance.pk,
                )

    def assert_safe_method_access(self, method):
        for basename in self.resources:
            urls = (
                self.list_url(basename),
                self.detail_url(basename),
            )

            for url in urls:
                with self.subTest(
                    resource=basename,
                    method=method,
                    url=url,
                ):
                    request = getattr(
                        self.client,
                        method.lower(),
                    )

                    response = request(url)

                    self.assertEqual(
                        response.status_code,
                        status.HTTP_200_OK,
                    )


class AnonymousReadAccessTests(PublicReadTestBase):
    """Anonymous users may browse football resources."""

    def test_anonymous_can_list_all_resources(self):
        self.assert_list_access()

    def test_anonymous_can_retrieve_all_resources(self):
        self.assert_detail_access()

    def test_anonymous_can_use_head(self):
        self.assert_safe_method_access("HEAD")

    def test_anonymous_can_use_options(self):
        self.assert_safe_method_access("OPTIONS")


class RegularUserReadAccessTests(PublicReadTestBase):
    """Authenticated regular users retain public read access."""

    def setUp(self):
        super().setUp()
        self.authenticate_as(self.regular_user)

    def test_regular_user_can_list_all_resources(self):
        self.assert_list_access()

    def test_regular_user_can_retrieve_all_resources(self):
        self.assert_detail_access()

    def test_regular_user_can_use_head(self):
        self.assert_safe_method_access("HEAD")

    def test_regular_user_can_use_options(self):
        self.assert_safe_method_access("OPTIONS")


class StaffReadAccessTests(PublicReadTestBase):
    """Authenticated staff retain public read access."""

    def setUp(self):
        super().setUp()
        self.authenticate_as(self.staff_user)

    def test_staff_can_list_all_resources(self):
        self.assert_list_access()

    def test_staff_can_retrieve_all_resources(self):
        self.assert_detail_access()

    def test_staff_can_use_head(self):
        self.assert_safe_method_access("HEAD")

    def test_staff_can_use_options(self):
        self.assert_safe_method_access("OPTIONS")


class WriteRejectionTestBase(AuthorizationTestBase):
    """Reusable assertions for restricted football writes."""

    writable_resources = (
        "league",
        "club",
        "player",
        "manager",
        "stadium",
        "fixture",
        "competition",
        "season",
        "competition-entry",
        "competition-group",
    )

    def assert_write_rejected(
        self, method, expected_status
    ):
        self.assertEqual(
            len(self.writable_resources),
            10,
        )

        for basename in self.writable_resources:
            with self.subTest(
                resource=basename,
                method=method,
            ):
                if method == "POST":
                    url = self.list_url(basename)
                else:
                    url = self.detail_url(basename)

                request = getattr(
                    self.client,
                    method.lower(),
                )

                if method == "DELETE":
                    response = request(url)
                else:
                    response = request(
                        url,
                        {},
                        format="json",
                    )

                self.assertEqual(
                    response.status_code,
                    expected_status,
                    response.data,
                )

                self.assertIn(
                    "detail",
                    response.data,
                )


class AnonymousWriteAccessTests(WriteRejectionTestBase):
    """Anonymous users cannot modify football records."""

    def test_anonymous_cannot_create_resources(self):
        self.assert_write_rejected(
            "POST",
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_anonymous_cannot_replace_resources(self):
        self.assert_write_rejected(
            "PUT",
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_anonymous_cannot_partially_update_resources(self):
        self.assert_write_rejected(
            "PATCH",
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_anonymous_cannot_delete_resources(self):
        self.assert_write_rejected(
            "DELETE",
            status.HTTP_401_UNAUTHORIZED,
        )


class RegularUserWriteAccessTests(WriteRejectionTestBase):
    """Regular users cannot modify football records."""

    def setUp(self):
        super().setUp()
        self.authenticate_as(self.regular_user)

    def test_regular_user_cannot_create_resources(self):
        self.assert_write_rejected(
            "POST",
            status.HTTP_403_FORBIDDEN,
        )

    def test_regular_user_cannot_replace_resources(self):
        self.assert_write_rejected(
            "PUT",
            status.HTTP_403_FORBIDDEN,
        )

    def test_regular_user_cannot_partially_update_resources(self):
        self.assert_write_rejected(
            "PATCH",
            status.HTTP_403_FORBIDDEN,
        )

    def test_regular_user_cannot_delete_resources(self):
        self.assert_write_rejected(
            "DELETE",
            status.HTTP_403_FORBIDDEN,
        )


class StaffWriteAccessTests(ResourceMutationMixin, WriteRejectionTestBase):
    """Verify valid football writes using real staff JWTs."""

    def setUp(self):
        super().setUp()
        self.authenticate_as(self.staff_user)




    def test_staff_can_create_all_resources(self):
        for basename in self.writable_resources:
            with self.subTest(resource=basename):
                model = type(self.resources[basename])
                payload, _ = self.resource_payload(basename)

                original_count = model.objects.count()

                response = self.client.post(
                    self.list_url(basename),
                    payload,
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_201_CREATED,
                    response.data,
                )

                self.assertEqual(
                    model.objects.count(),
                    original_count + 1,
                )

                instance = model.objects.get(
                    pk=response.data["id"]
                )

                self.assert_persisted_fields(
                    instance,
                    payload,
                )

    def test_staff_can_replace_all_resources(self):
        for basename in self.writable_resources:
            with self.subTest(resource=basename):
                model = type(self.resources[basename])

                payload, changes = self.resource_payload(
                    basename
                )

                instance = self.create_disposable_record(
                    model,
                    payload,
                )

                original_id = instance.pk
                original_count = model.objects.count()

                updated_payload = {
                    **payload,
                    **changes,
                }

                url = reverse(
                    f"{basename}-detail",
                    kwargs={"pk": original_id},
                )

                response = self.client.put(
                    url,
                    updated_payload,
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK,
                    response.data,
                )

                self.assertEqual(
                    response.data["id"],
                    original_id,
                )

                self.assertEqual(
                    model.objects.count(),
                    original_count,
                )

                self.assert_persisted_fields(
                    instance,
                    updated_payload,
                )

    def test_staff_can_partially_update_all_resources(self):
        for basename in self.writable_resources:
            with self.subTest(resource=basename):
                model = type(self.resources[basename])

                payload, changes = self.resource_payload(
                    basename
                )

                instance = self.create_disposable_record(
                    model,
                    payload,
                )

                original_id = instance.pk
                original_count = model.objects.count()

                url = reverse(
                    f"{basename}-detail",
                    kwargs={"pk": original_id},
                )

                response = self.client.patch(
                    url,
                    changes,
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK,
                    response.data,
                )

                self.assertEqual(
                    response.data["id"],
                    original_id,
                )

                self.assertEqual(
                    model.objects.count(),
                    original_count,
                )

                self.assert_persisted_fields(
                    instance,
                    {**payload, **changes},
                )

    def test_staff_can_delete_all_resources(self):
        for basename in self.writable_resources:
            with self.subTest(resource=basename):
                model = type(self.resources[basename])
                payload, _ = self.resource_payload(basename)

                instance = self.create_disposable_record(
                    model,
                    payload,
                )

                original_id = instance.pk
                original_count = model.objects.count()

                url = reverse(
                    f"{basename}-detail",
                    kwargs={"pk": original_id},
                )

                response = self.client.delete(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_204_NO_CONTENT,
                    response.data,
                )

                self.assertFalse(
                    model.objects.filter(
                        pk=original_id
                    ).exists()
                )

                self.assertEqual(
                    model.objects.count(),
                    original_count - 1,
                )


class CustomEndpointAuthorizationTests(KnockoutProgressionMixin, AuthorizationTestBase):
    """Verify custom competition endpoint authorization."""

    def setUp(self):
        super().setUp()

        self.standings_url = reverse(
            "season-standings",
            kwargs={"pk": self.season.pk},
        )

        self.group_standings_url = reverse(
            "season-group-standings",
            kwargs={"pk": self.cup_season.pk},
        )

        self.progress_url = reverse(
            "knockout-round-progress",
            kwargs={"pk": self.knockout_round.pk},
        )

    def assert_standings_access(self):
        response = self.client.get(self.standings_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["competition"],
            self.competition.name,
        )

        self.assertEqual(
            response.data["season"],
            self.season.name,
        )

        self.assertIn("standings", response.data)

    def assert_group_standings_access(self):
        response = self.client.get(
            self.group_standings_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["competition"],
            self.cup.name,
        )

        self.assertEqual(
            response.data["season"],
            self.cup_season.name,
        )

        self.assertIn("groups", response.data)



    def test_anonymous_can_access_standings(self):
        self.assert_standings_access()

    def test_regular_user_can_access_standings(self):
        self.authenticate_as(self.regular_user)
        self.assert_standings_access()

    def test_staff_can_access_standings(self):
        self.authenticate_as(self.staff_user)
        self.assert_standings_access()

    def test_anonymous_can_access_group_standings(self):
        self.assert_group_standings_access()

    def test_regular_user_can_access_group_standings(self):
        self.authenticate_as(self.regular_user)
        self.assert_group_standings_access()

    def test_staff_can_access_group_standings(self):
        self.authenticate_as(self.staff_user)
        self.assert_group_standings_access()

    def test_anonymous_cannot_progress_eligible_round(self):
        self.assert_progression_rejected(
            status.HTTP_401_UNAUTHORIZED
        )

    def test_regular_user_cannot_progress_eligible_round(self):
        self.authenticate_as(self.regular_user)

        self.assert_progression_rejected(
            status.HTTP_403_FORBIDDEN
        )

    def test_staff_can_progress_eligible_round(self):
        self.authenticate_as(self.staff_user)

        next_round = self.prepare_progression()

        response = self.client.post(
            self.progress_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            response.data["message"],
            "Knockout round progressed successfully.",
        )

        self.assertEqual(
            len(response.data["created_ties"]),
            1,
        )

        new_tie = KnockoutTie.objects.get(
            knockout_round=next_round
        )

        self.assertEqual(
            {
                new_tie.home_club_id,
                new_tie.away_club_id,
            },
            {
                self.liverpool.pk,
                self.chelsea.pk,
            },
        )

        self.assertFalse(new_tie.is_completed)

        self.assertEqual(
            response.data["created_ties"][0]["id"],
            new_tie.pk,
        )

    def test_staff_cannot_progress_incomplete_round(self):
        self.authenticate_as(self.staff_user)

        next_round = self.prepare_progression(
            completed=False
        )

        response = self.client.post(
            self.progress_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertEqual(
            response.data["error"],
            "All knockout ties must be completed before progression.",
        )

        self.assertFalse(
            KnockoutTie.objects.filter(
                knockout_round=next_round
            ).exists()
        )

    def test_staff_cannot_progress_round_twice(self):
        self.authenticate_as(self.staff_user)

        next_round = self.prepare_progression()

        first_response = self.client.post(
            self.progress_url,
            {},
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_201_CREATED,
            first_response.data,
        )

        original_ties = KnockoutTie.objects.count()
        original_matches = Match.objects.count()

        second_response = self.client.post(
            self.progress_url,
            {},
            format="json",
        )

        self.assertEqual(
            second_response.status_code,
            status.HTTP_400_BAD_REQUEST,
            second_response.data,
        )

        self.assertEqual(
            second_response.data["error"],
            "The next round already contains knockout ties.",
        )

        self.assertEqual(
            KnockoutTie.objects.filter(
                knockout_round=next_round
            ).count(),
            1,
        )

        self.assertEqual(
            KnockoutTie.objects.count(),
            original_ties,
        )

        self.assertEqual(
            Match.objects.count(),
            original_matches,
        )


class RoleChangeAuthorizationTests(KnockoutProgressionMixin, AuthorizationTestBase):
    """Verify that JWT authorization uses current account privileges."""

    def setUp(self):
        super().setUp()

        self.standings_url = reverse(
            "season-standings",
            kwargs={"pk": self.season.pk},
        )

        self.group_standings_url = reverse(
            "season-group-standings",
            kwargs={"pk": self.cup_season.pk},
        )

        self.progress_url = reverse(
            "knockout-round-progress",
            kwargs={"pk": self.knockout_round.pk},
        )



    def update_league(self, name):
        return self.client.patch(
            self.detail_url("league"),
            {"name": name},
            format="json",
        )

    def change_staff_status(self, user, is_staff):
        user.is_staff = is_staff
        user.save(update_fields=["is_staff"])

    def test_demoted_staff_cannot_write_with_existing_token(self):
        self.authenticate_as(self.staff_user)

        response = self.update_league("Updated Premier League")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.change_staff_status(self.staff_user, False)

        response = self.update_league("Unauthorized Update")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
            response.data,
        )

        self.league.refresh_from_db()

        self.assertEqual(
            self.league.name,
            "Updated Premier League",
        )

    def test_demoted_staff_retains_public_read_access(self):
        self.authenticate_as(self.staff_user)

        self.change_staff_status(self.staff_user, False)

        response = self.client.get(
            self.detail_url("league")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        profile = self.client.get(
            reverse("authentication:current-user")
        )

        self.assertEqual(
            profile.status_code,
            status.HTTP_200_OK,
        )

        self.assertFalse(profile.data["is_staff"])

    def test_promoted_user_can_write_with_existing_token(self):
        self.authenticate_as(self.regular_user)

        response = self.update_league("Unauthorized Update")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
            response.data,
        )

        self.change_staff_status(self.regular_user, True)

        response = self.update_league("Promoted User Update")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.league.refresh_from_db()

        self.assertEqual(
            self.league.name,
            "Promoted User Update",
        )

    def test_promoted_then_demoted_user_loses_write_access(self):
        self.authenticate_as(self.regular_user)

        self.change_staff_status(self.regular_user, True)

        response = self.update_league("Authorized Update")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.change_staff_status(self.regular_user, False)

        response = self.update_league("Unauthorized Update")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
            response.data,
        )

        self.league.refresh_from_db()

        self.assertEqual(
            self.league.name,
            "Authorized Update",
        )

    def test_deactivated_staff_cannot_write(self):
        self.authenticate_as(self.staff_user)

        original_name = self.league.name

        self.staff_user.is_active = False
        self.staff_user.save(update_fields=["is_active"])

        response = self.update_league("Unauthorized Update")

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
            response.data,
        )

        self.league.refresh_from_db()
        self.assertEqual(self.league.name, original_name)

    def test_deleted_staff_cannot_write(self):
        self.authenticate_as(self.staff_user)

        original_name = self.league.name

        self.staff_user.delete()

        response = self.update_league("Unauthorized Update")

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
            response.data,
        )

        self.league.refresh_from_db()
        self.assertEqual(self.league.name, original_name)

    def test_regular_user_cannot_assign_own_staff_privileges(self):
        self.authenticate_as(self.regular_user)

        response = self.client.patch(
            reverse("authentication:current-user"),
            {
                "is_staff": True,
                "is_superuser": True,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
            response.data,
        )

        self.regular_user.refresh_from_db()

        self.assertFalse(self.regular_user.is_staff)
        self.assertFalse(self.regular_user.is_superuser)

        response = self.update_league("Unauthorized Update")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
            response.data,
        )

    def test_demoted_staff_cannot_progress_round(self):
        self.authenticate_as(self.staff_user)

        self.change_staff_status(self.staff_user, False)

        self.assert_progression_rejected(
            status.HTTP_403_FORBIDDEN
        )

    def test_promoted_user_can_progress_round(self):
        self.authenticate_as(self.regular_user)

        next_round = self.prepare_progression()

        self.change_staff_status(self.regular_user, True)

        response = self.client.post(
            self.progress_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            KnockoutTie.objects.filter(
                knockout_round=next_round
            ).count(),
            1,
        )

    def test_superuser_without_staff_status_cannot_write(self):
        self.regular_user.is_superuser = True

        self.regular_user.save(
            update_fields=["is_superuser"]
        )

        self.authenticate_as(self.regular_user)

        self.assertFalse(self.regular_user.is_staff)

        original_name = self.league.name

        response = self.update_league("Unauthorized Update")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
            response.data,
        )

        self.league.refresh_from_db()
        self.assertEqual(self.league.name, original_name)


class AuthenticationAuthorizationIntegrationTests(AuthorizationTestBase):
    """Verify authentication and endpoint permissions work together."""

    def update_league(self, name="Integration Test League"):
        return self.client.patch(
            self.detail_url("league"),
            {"name": name},
            format="json",
        )

    def assert_write_rejected(self, expected_status):
        original_name = self.league.name

        response = self.update_league()

        self.assertEqual(
            response.status_code,
            expected_status,
            response.data,
        )

        self.league.refresh_from_db()

        self.assertEqual(
            self.league.name,
            original_name,
        )

    def assert_write_allowed(self):
        response = self.update_league()

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.league.refresh_from_db()

        self.assertEqual(
            self.league.name,
            "Integration Test League",
        )

    def test_invalid_jwt_rejected_on_public_endpoint(self):
        self.client.credentials(
            HTTP_AUTHORIZATION="Bearer invalid-token"
        )

        response = self.client.get(
            self.detail_url("league")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
            response.data,
        )

    def test_expired_jwt_rejected_on_public_endpoint(self):
        from rest_framework_simplejwt.tokens import AccessToken

        token = AccessToken.for_user(self.regular_user)

        token.set_exp(
            from_time=timezone.now() - timedelta(minutes=5),
            lifetime=timedelta(minutes=1),
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token}"
        )

        response = self.client.get(
            self.detail_url("league")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
            response.data,
        )

    def test_refresh_token_cannot_authorize_write(self):
        tokens = self.authenticate_as(self.staff_user)

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {tokens['refresh']}"
        )

        self.assert_write_rejected(
            status.HTTP_401_UNAUTHORIZED
        )

    def test_regular_jwt_takes_precedence_over_staff_session(self):
        tokens = self.authenticate_as(self.regular_user)

        self.client.force_login(self.staff_user)

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {tokens['access']}"
        )

        self.assert_write_rejected(
            status.HTTP_403_FORBIDDEN
        )

    def test_staff_jwt_takes_precedence_over_regular_session(self):
        tokens = self.authenticate_as(self.staff_user)

        self.client.force_login(self.regular_user)

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {tokens['access']}"
        )

        self.assert_write_allowed()

    def test_invalid_jwt_cannot_fall_back_to_staff_session(self):
        self.client.force_login(self.staff_user)

        self.client.credentials(
            HTTP_AUTHORIZATION="Bearer invalid-token"
        )

        self.assert_write_rejected(
            status.HTTP_401_UNAUTHORIZED
        )

    def test_regular_session_cannot_write(self):
        self.clear_authentication()

        self.client.force_login(self.regular_user)

        self.assert_write_rejected(
            status.HTTP_403_FORBIDDEN
        )

    def test_staff_session_can_write(self):
        self.clear_authentication()

        self.client.force_login(self.staff_user)

        self.assert_write_allowed()

    def test_refreshed_staff_access_token_can_write(self):
        tokens = self.authenticate_as(self.staff_user)

        self.clear_authentication()

        response = self.client.post(
            reverse("authentication:token-refresh"),
            {"refresh": tokens["refresh"]},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertNotEqual(
            response.data["refresh"],
            tokens["refresh"],
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {response.data['access']}"
        )

        self.assert_write_allowed()

    def test_existing_staff_access_survives_refresh_blacklisting(self):
        tokens = self.authenticate_as(self.staff_user)

        self.clear_authentication()

        response = self.client.post(
            reverse("authentication:token-blacklist"),
            {"refresh": tokens["refresh"]},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        response = self.client.post(
            reverse("authentication:token-refresh"),
            {"refresh": tokens["refresh"]},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
            response.data,
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {tokens['access']}"
        )

        self.assert_write_allowed()
