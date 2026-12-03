from datetime import date

from django.test import TestCase
from django.urls import reverse

from rest_framework import status

from config.test_helpers import (
    create_staff_user,
    staff_api_client,
)

from leagues.models import League
from clubs.models import Club
from competitions.models import (
    Competition,
    Season,
    CompetitionEntry,
)


class CompetitionEntryAPITests(TestCase):

    def setUp(self):
        self.staff_user = create_staff_user()
        self.client = staff_api_client(user=self.staff_user)

        self.league = League.objects.create(
            name="Premier League",
            country="England",
            code="EPL",
        )

        self.liverpool = Club.objects.create(
            name="Liverpool",
            short_name="LIV",
            league=self.league,
        )

        self.arsenal = Club.objects.create(
            name="Arsenal",
            short_name="ARS",
            league=self.league,
        )

        self.chelsea = Club.objects.create(
            name="Chelsea",
            short_name="CHE",
            league=self.league,
        )

        self.competition = Competition.objects.create(
            name="Premier League",
            country="England",
            confederation="UEFA",
            competition_type="LEAGUE",
        )

        self.season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 15),
            end_date=date(2027, 5, 23),
            is_current=True,
        )

        self.previous_season = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 8, 15),
            end_date=date(2026, 5, 24),
            is_current=False,
        )

        self.entry = CompetitionEntry.objects.create(
            season=self.season,
            club=self.liverpool,
        )

        self.list_url = reverse(
            "competition-entry-list"
        )

        self.detail_url = reverse(
            "competition-entry-detail",
            args=[self.entry.pk],
        )

    def test_get_competition_entries(self):
        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)

        self.assertEqual(
            response.data[0]["id"],
            self.entry.pk,
        )

    def test_get_competition_entry_by_id(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["club"],
            self.liverpool.pk,
        )

        self.assertEqual(
            response.data["season"],
            self.season.pk,
        )

    def test_create_competition_entry(self):
        payload = {
            "season": self.season.pk,
            "club": self.arsenal.pk,
        }

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertTrue(
            CompetitionEntry.objects.filter(
                season=self.season,
                club=self.arsenal,
            ).exists()
        )

        self.assertIsNone(response.data["group"])

    def test_put_competition_entry(self):
        payload = {
            "season": self.previous_season.pk,
            "club": self.arsenal.pk,
            "group": None,
        }

        response = self.client.put(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.season_id,
            self.previous_season.pk,
        )

        self.assertEqual(
            self.entry.club_id,
            self.arsenal.pk,
        )

    def test_patch_competition_entry(self):
        response = self.client.patch(
            self.detail_url,
            {"club": self.chelsea.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.club_id,
            self.chelsea.pk,
        )

        self.assertEqual(
            self.entry.season_id,
            self.season.pk,
        )

    def test_delete_competition_entry(self):
        response = self.client.delete(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            CompetitionEntry.objects.filter(
                pk=self.entry.pk,
            ).exists()
        )

        self.assertTrue(
            Club.objects.filter(
                pk=self.liverpool.pk,
            ).exists()
        )

        self.assertTrue(
            Season.objects.filter(
                pk=self.season.pk,
            ).exists()
        )

    def test_get_nonexistent_competition_entry(self):
        url = reverse(
            "competition-entry-detail",
            args=[999999],
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )


from competitions.models import CompetitionGroup


class CompetitionEntryValidationAPITests(TestCase):

    def setUp(self):
        CompetitionEntryAPITests.setUp(self)

        self.group = CompetitionGroup.objects.create(
            season=self.season,
            name="Group A",
        )

        self.previous_group = CompetitionGroup.objects.create(
            season=self.previous_season,
            name="Group A",
        )

        self.payload = {
            "season": self.season.pk,
            "club": self.arsenal.pk,
        }

    def assert_invalid_create(self, payload, field):
        count_before = CompetitionEntry.objects.count()

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn(field, response.data)

        self.assertEqual(
            CompetitionEntry.objects.count(),
            count_before,
        )

    def assert_invalid_patch(self, payload, field):
        original_season = self.entry.season_id
        original_club = self.entry.club_id
        original_group = self.entry.group_id

        response = self.client.patch(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn(field, response.data)

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.season_id,
            original_season,
        )

        self.assertEqual(
            self.entry.club_id,
            original_club,
        )

        self.assertEqual(
            self.entry.group_id,
            original_group,
        )

    def test_missing_season(self):
        payload = self.payload.copy()
        payload.pop("season")

        self.assert_invalid_create(
            payload,
            "season",
        )

    def test_missing_club(self):
        payload = self.payload.copy()
        payload.pop("club")

        self.assert_invalid_create(
            payload,
            "club",
        )

    def test_invalid_season_id(self):
        payload = {
            **self.payload,
            "season": 999999,
        }

        self.assert_invalid_create(
            payload,
            "season",
        )

    def test_invalid_club_id(self):
        payload = {
            **self.payload,
            "club": 999999,
        }

        self.assert_invalid_create(
            payload,
            "club",
        )

    def test_null_season(self):
        payload = {
            **self.payload,
            "season": None,
        }

        self.assert_invalid_create(
            payload,
            "season",
        )

    def test_null_club(self):
        payload = {
            **self.payload,
            "club": None,
        }

        self.assert_invalid_create(
            payload,
            "club",
        )

    def test_invalid_group_id(self):
        payload = {
            **self.payload,
            "group": 999999,
        }

        self.assert_invalid_create(
            payload,
            "group",
        )

    def test_create_without_group(self):
        response = self.client.post(
            self.list_url,
            self.payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        entry = CompetitionEntry.objects.get(
            pk=response.data["id"],
        )

        self.assertIsNone(entry.group_id)

    def test_create_with_null_group(self):
        payload = {
            **self.payload,
            "group": None,
        }

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        entry = CompetitionEntry.objects.get(
            pk=response.data["id"],
        )

        self.assertIsNone(entry.group_id)

    def test_create_with_valid_group(self):
        payload = {
            **self.payload,
            "group": self.group.pk,
        }

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        entry = CompetitionEntry.objects.get(
            pk=response.data["id"],
        )

        self.assertEqual(
            entry.group_id,
            self.group.pk,
        )

        self.assertEqual(
            entry.season_id,
            self.season.pk,
        )

    def test_create_with_group_from_another_season(self):
        payload = {
            **self.payload,
            "group": self.previous_group.pk,
        }

        self.assert_invalid_create(
            payload,
            "group",
        )

    def test_patch_invalid_season(self):
        self.assert_invalid_patch(
            {"season": 999999},
            "season",
        )

    def test_patch_invalid_club(self):
        self.assert_invalid_patch(
            {"club": 999999},
            "club",
        )

    def test_patch_group_from_another_season(self):
        self.assert_invalid_patch(
            {"group": self.previous_group.pk},
            "group",
        )

    def test_patch_season_with_incompatible_group(self):
        self.entry.group = self.group
        self.entry.save(update_fields=["group"])

        self.assert_invalid_patch(
            {"season": self.previous_season.pk},
            "group",
        )


from django.db import IntegrityError, transaction


class CompetitionEntryDuplicateAPITests(TestCase):

    def setUp(self):
        CompetitionEntryAPITests.setUp(self)

        self.arsenal_entry = CompetitionEntry.objects.create(
            season=self.season,
            club=self.arsenal,
        )

        self.previous_entry = CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.liverpool,
        )

        self.other_competition = Competition.objects.create(
            name="UEFA Champions League",
            confederation="UEFA",
            competition_type="CONTINENTAL_CUP",
        )

        self.other_season = Season.objects.create(
            competition=self.other_competition,
            name="2026/27",
            start_date=date(2026, 9, 1),
            end_date=date(2027, 6, 1),
            is_current=True,
        )

    def test_reject_duplicate_registration(self):
        count_before = CompetitionEntry.objects.count()

        response = self.client.post(
            self.list_url,
            {
                "season": self.season.pk,
                "club": self.liverpool.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("non_field_errors", response.data)

        self.assertEqual(
            CompetitionEntry.objects.count(),
            count_before,
        )

    def test_reject_patch_duplicate_club(self):
        response = self.client.patch(
            self.detail_url,
            {"club": self.arsenal.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("non_field_errors", response.data)

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.club_id,
            self.liverpool.pk,
        )

    def test_reject_patch_duplicate_season(self):
        response = self.client.patch(
            self.detail_url,
            {"season": self.previous_season.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("non_field_errors", response.data)

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.season_id,
            self.season.pk,
        )

    def test_reject_put_duplicate_registration(self):
        response = self.client.put(
            self.detail_url,
            {
                "season": self.season.pk,
                "club": self.arsenal.pk,
                "group": None,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("non_field_errors", response.data)

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.club_id,
            self.liverpool.pk,
        )

        self.assertEqual(
            self.entry.season_id,
            self.season.pk,
        )

    def test_allow_same_club_different_seasons(self):
        response = self.client.post(
            self.list_url,
            {
                "season": self.previous_season.pk,
                "club": self.arsenal.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            CompetitionEntry.objects.filter(
                club=self.arsenal,
            ).count(),
            2,
        )

    def test_allow_same_club_different_competitions(self):
        response = self.client.post(
            self.list_url,
            {
                "season": self.other_season.pk,
                "club": self.liverpool.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertTrue(
            CompetitionEntry.objects.filter(
                season=self.other_season,
                club=self.liverpool,
            ).exists()
        )

    def test_allow_update_existing_registration(self):
        count_before = CompetitionEntry.objects.count()

        response = self.client.put(
            self.detail_url,
            {
                "season": self.season.pk,
                "club": self.liverpool.pk,
                "group": None,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            CompetitionEntry.objects.count(),
            count_before,
        )


class CompetitionEntryConstraintTests(TestCase):

    def setUp(self):
        CompetitionEntryAPITests.setUp(self)

    def assert_unique_constraint(self, operation):
        with self.assertRaises(IntegrityError) as context:
            with transaction.atomic():
                operation()

        cause = context.exception.__cause__
        diagnostic = getattr(cause, "diag", None)

        self.assertEqual(
            getattr(diagnostic, "constraint_name", None),
            "unique_club_per_competition_season",
        )

    def test_database_rejects_duplicate_registration(self):
        self.assert_unique_constraint(
            lambda: CompetitionEntry.objects.create(
                season=self.season,
                club=self.liverpool,
            )
        )

        self.assertEqual(
            CompetitionEntry.objects.filter(
                season=self.season,
                club=self.liverpool,
            ).count(),
            1,
        )

    def test_database_rejects_duplicate_club_update(self):
        CompetitionEntry.objects.create(
            season=self.season,
            club=self.arsenal,
        )

        self.assert_unique_constraint(
            lambda: CompetitionEntry.objects.filter(
                pk=self.entry.pk,
            ).update(club=self.arsenal)
        )

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.club_id,
            self.liverpool.pk,
        )

    def test_database_rejects_duplicate_season_update(self):
        CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.liverpool,
        )

        self.assert_unique_constraint(
            lambda: CompetitionEntry.objects.filter(
                pk=self.entry.pk,
            ).update(season=self.previous_season)
        )

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.season_id,
            self.season.pk,
        )

    def test_database_allows_same_club_different_seasons(self):
        CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.liverpool,
        )

        self.assertEqual(
            CompetitionEntry.objects.filter(
                club=self.liverpool,
            ).count(),
            2,
        )

    def test_database_allows_different_clubs_same_season(self):
        CompetitionEntry.objects.create(
            season=self.season,
            club=self.arsenal,
        )

        self.assertEqual(
            CompetitionEntry.objects.filter(
                season=self.season,
            ).count(),
            2,
        )


class CompetitionEntryFilteringAPITests(TestCase):

    def setUp(self):
        CompetitionEntryAPITests.setUp(self)

        self.arsenal_entry = CompetitionEntry.objects.create(
            season=self.season,
            club=self.arsenal,
        )

        self.previous_liverpool_entry = (
            CompetitionEntry.objects.create(
                season=self.previous_season,
                club=self.liverpool,
            )
        )

        self.previous_chelsea_entry = (
            CompetitionEntry.objects.create(
                season=self.previous_season,
                club=self.chelsea,
            )
        )

        self.other_competition = Competition.objects.create(
            name="UEFA Champions League",
            confederation="UEFA",
            competition_type="CONTINENTAL_CUP",
        )

        self.other_season = Season.objects.create(
            competition=self.other_competition,
            name="2026/27",
            start_date=date(2026, 9, 1),
            end_date=date(2027, 6, 1),
            is_current=True,
        )

        self.other_liverpool_entry = (
            CompetitionEntry.objects.create(
                season=self.other_season,
                club=self.liverpool,
            )
        )

        self.other_arsenal_entry = (
            CompetitionEntry.objects.create(
                season=self.other_season,
                club=self.arsenal,
            )
        )

        self.all_entries = [
            self.entry,
            self.arsenal_entry,
            self.previous_liverpool_entry,
            self.previous_chelsea_entry,
            self.other_liverpool_entry,
            self.other_arsenal_entry,
        ]

    def assert_filtered_entries(self, params, expected):
        response = self.client.get(
            self.list_url,
            params,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        returned_ids = [
            entry["id"]
            for entry in response.data
        ]

        expected_ids = [
            entry.pk
            for entry in expected
        ]

        self.assertCountEqual(
            returned_ids,
            expected_ids,
        )

    def test_filter_by_season(self):
        self.assert_filtered_entries(
            {"season": self.season.pk},
            [
                self.entry,
                self.arsenal_entry,
            ],
        )

    def test_filter_by_club(self):
        self.assert_filtered_entries(
            {"club": self.liverpool.pk},
            [
                self.entry,
                self.previous_liverpool_entry,
                self.other_liverpool_entry,
            ],
        )

    def test_filter_by_competition(self):
        self.assert_filtered_entries(
            {"competition": self.competition.pk},
            [
                self.entry,
                self.arsenal_entry,
                self.previous_liverpool_entry,
                self.previous_chelsea_entry,
            ],
        )

    def test_filter_by_season_and_club(self):
        self.assert_filtered_entries(
            {
                "season": self.season.pk,
                "club": self.arsenal.pk,
            },
            [self.arsenal_entry],
        )

    def test_filter_by_season_and_competition(self):
        self.assert_filtered_entries(
            {
                "season": self.previous_season.pk,
                "competition": self.competition.pk,
            },
            [
                self.previous_liverpool_entry,
                self.previous_chelsea_entry,
            ],
        )

    def test_filter_by_club_and_competition(self):
        self.assert_filtered_entries(
            {
                "club": self.liverpool.pk,
                "competition": self.competition.pk,
            },
            [
                self.entry,
                self.previous_liverpool_entry,
            ],
        )

    def test_combine_all_filters(self):
        self.assert_filtered_entries(
            {
                "season": self.other_season.pk,
                "club": self.liverpool.pk,
                "competition": self.other_competition.pk,
            },
            [self.other_liverpool_entry],
        )

    def test_conflicting_filters_return_empty(self):
        self.assert_filtered_entries(
            {
                "season": self.season.pk,
                "competition": self.other_competition.pk,
            },
            [],
        )

    def test_nonexistent_season_returns_empty(self):
        self.assert_filtered_entries(
            {"season": 999999},
            [],
        )

    def test_nonexistent_club_returns_empty(self):
        self.assert_filtered_entries(
            {"club": 999999},
            [],
        )

    def test_nonexistent_competition_returns_empty(self):
        self.assert_filtered_entries(
            {"competition": 999999},
            [],
        )

    def test_empty_filters_return_all_entries(self):
        self.assert_filtered_entries(
            {
                "season": "",
                "club": "",
                "competition": "",
            },
            self.all_entries,
        )

    def test_no_filters_returns_all_entries(self):
        self.assert_filtered_entries(
            {},
            self.all_entries,
        )


class CompetitionEntryFilterValidationAPITests(TestCase):

    def setUp(self):
        CompetitionEntryAPITests.setUp(self)

        self.client = staff_api_client(
            user=self.staff_user,
            raise_request_exception=False,
        )

    def assert_invalid_filter(self, params, field):
        response = self.client.get(
            self.list_url,
            params,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            f"Unexpected status for filters: {params}",
        )

        self.assertIn(
            field,
            response.data,
        )

    def test_reject_nonnumeric_season(self):
        self.assert_invalid_filter(
            {"season": "abc"},
            "season",
        )

    def test_reject_negative_season(self):
        self.assert_invalid_filter(
            {"season": -1},
            "season",
        )

    def test_reject_zero_season(self):
        self.assert_invalid_filter(
            {"season": 0},
            "season",
        )

    def test_reject_decimal_season(self):
        self.assert_invalid_filter(
            {"season": "1.5"},
            "season",
        )

    def test_reject_nonnumeric_club(self):
        self.assert_invalid_filter(
            {"club": "abc"},
            "club",
        )

    def test_reject_negative_club(self):
        self.assert_invalid_filter(
            {"club": -1},
            "club",
        )

    def test_reject_zero_club(self):
        self.assert_invalid_filter(
            {"club": 0},
            "club",
        )

    def test_reject_decimal_club(self):
        self.assert_invalid_filter(
            {"club": "1.5"},
            "club",
        )

    def test_reject_nonnumeric_competition(self):
        self.assert_invalid_filter(
            {"competition": "abc"},
            "competition",
        )

    def test_reject_negative_competition(self):
        self.assert_invalid_filter(
            {"competition": -1},
            "competition",
        )

    def test_reject_zero_competition(self):
        self.assert_invalid_filter(
            {"competition": 0},
            "competition",
        )

    def test_reject_decimal_competition(self):
        self.assert_invalid_filter(
            {"competition": "1.5"},
            "competition",
        )

    def test_valid_season_invalid_club(self):
        self.assert_invalid_filter(
            {
                "season": self.season.pk,
                "club": "abc",
            },
            "club",
        )

    def test_valid_club_invalid_competition(self):
        self.assert_invalid_filter(
            {
                "club": self.liverpool.pk,
                "competition": "abc",
            },
            "competition",
        )

    def test_valid_competition_invalid_season(self):
        self.assert_invalid_filter(
            {
                "competition": self.competition.pk,
                "season": "abc",
            },
            "season",
        )


from django.utils import timezone
from fixtures.models import Match
from competitions.models import KnockoutRound, KnockoutTie


class CompetitionEntryGroupAssignmentAPITests(TestCase):

    def setUp(self):
        CompetitionEntryAPITests.setUp(self)

        self.group_a = CompetitionGroup.objects.create(
            season=self.season,
            name="Group A",
        )

        self.group_b = CompetitionGroup.objects.create(
            season=self.season,
            name="Group B",
        )

        self.entry.group = self.group_a
        self.entry.save(update_fields=["group"])

        self.arsenal_entry = CompetitionEntry.objects.create(
            season=self.season,
            club=self.arsenal,
            group=self.group_a,
        )

    def create_fixture(
        self,
        home=None,
        away=None,
        season=None,
        knockout_tie=None,
    ):
        return Match.objects.create(
            season=season or self.season,
            home_club=home or self.liverpool,
            away_club=away or self.arsenal,
            kickoff=timezone.now(),
            status="SCHEDULED",
            knockout_tie=knockout_tie,
            leg=1 if knockout_tie else None,
        )

    def create_knockout_fixture(self):
        knockout_round = KnockoutRound.objects.create(
            season=self.season,
            name="SEMI_FINAL",
            order=1,
            tie_format="SINGLE_LEG",
        )

        tie = KnockoutTie.objects.create(
            knockout_round=knockout_round,
            home_club=self.liverpool,
            away_club=self.arsenal,
        )

        return self.create_fixture(
            knockout_tie=tie,
        )

    def assert_group_update(
        self,
        group,
        expected_status,
    ):
        original_group_id = self.entry.group_id

        response = self.client.patch(
            self.detail_url,
            {"group": group.pk if group else None},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            expected_status,
            response.data,
        )

        self.entry.refresh_from_db()

        if expected_status == status.HTTP_200_OK:
            self.assertEqual(
                self.entry.group_id,
                group.pk if group else None,
            )
        else:
            self.assertIn("group", response.data)

            self.assertEqual(
                self.entry.group_id,
                original_group_id,
            )

    def test_assign_group_to_existing_registration(self):
        self.entry.group = None
        self.entry.save(update_fields=["group"])

        self.assert_group_update(
            self.group_a,
            status.HTTP_200_OK,
        )

    def test_change_group_before_fixtures_exist(self):
        self.assert_group_update(
            self.group_b,
            status.HTTP_200_OK,
        )

    def test_remove_group_before_fixtures_exist(self):
        self.assert_group_update(
            None,
            status.HTTP_200_OK,
        )

    def test_reject_group_change_after_fixtures_exist(self):
        fixture = self.create_fixture()

        self.assert_group_update(
            self.group_b,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertTrue(
            Match.objects.filter(pk=fixture.pk).exists()
        )

    def test_reject_group_removal_after_fixtures_exist(self):
        self.create_fixture()

        self.assert_group_update(
            None,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_allow_unchanged_group_after_fixtures_exist(self):
        self.create_fixture()

        self.assert_group_update(
            self.group_a,
            status.HTTP_200_OK,
        )

    def test_reject_group_change_for_away_club(self):
        self.create_fixture(
            home=self.arsenal,
            away=self.liverpool,
        )

        self.assert_group_update(
            self.group_b,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_allow_group_change_with_knockout_only(self):
        self.create_knockout_fixture()

        self.assert_group_update(
            self.group_b,
            status.HTTP_200_OK,
        )

    def test_allow_group_removal_with_knockout_only(self):
        self.create_knockout_fixture()

        self.assert_group_update(
            None,
            status.HTTP_200_OK,
        )

    def test_allow_group_change_with_other_season_fixtures(self):
        CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.liverpool,
        )

        CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.arsenal,
        )

        self.create_fixture(
            season=self.previous_season,
        )

        self.assert_group_update(
            self.group_b,
            status.HTTP_200_OK,
        )

    def test_allow_group_change_with_unrelated_fixtures(self):
        CompetitionEntry.objects.create(
            season=self.season,
            club=self.chelsea,
            group=self.group_a,
        )

        self.create_fixture(
            home=self.arsenal,
            away=self.chelsea,
        )

        self.assert_group_update(
            self.group_b,
            status.HTTP_200_OK,
        )


class CompetitionEntryReassignmentAPITests(TestCase):

    def setUp(self):
        CompetitionEntryAPITests.setUp(self)

        self.client = staff_api_client(
            user=self.staff_user,
            raise_request_exception=False,
        )

        self.arsenal_entry = CompetitionEntry.objects.create(
            season=self.season,
            club=self.arsenal,
        )

    def create_fixture(
        self,
        home=None,
        away=None,
        season=None,
        knockout_tie=None,
    ):
        return Match.objects.create(
            season=season or self.season,
            home_club=home or self.liverpool,
            away_club=away or self.arsenal,
            kickoff=timezone.now(),
            status="SCHEDULED",
            knockout_tie=knockout_tie,
            leg=1 if knockout_tie else None,
        )

    def create_knockout_tie(self):
        knockout_round = KnockoutRound.objects.create(
            season=self.season,
            name="SEMI_FINAL",
            order=1,
            tie_format="SINGLE_LEG",
        )

        return KnockoutTie.objects.create(
            knockout_round=knockout_round,
            home_club=self.liverpool,
            away_club=self.arsenal,
        )

    def assert_reassignment(
        self,
        payload,
        expected_status,
        error_field=None,
    ):
        original_club_id = self.entry.club_id
        original_season_id = self.entry.season_id

        response = self.client.patch(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            expected_status,
        )

        self.entry.refresh_from_db()

        if expected_status == status.HTTP_200_OK:
            self.assertEqual(
                self.entry.club_id,
                payload.get("club", original_club_id),
            )

            self.assertEqual(
                self.entry.season_id,
                payload.get("season", original_season_id),
            )
        else:
            self.assertIn(error_field, response.data)

            self.assertEqual(
                self.entry.club_id,
                original_club_id,
            )

            self.assertEqual(
                self.entry.season_id,
                original_season_id,
            )

    def test_allow_club_change_without_fixtures(self):
        self.assert_reassignment(
            {"club": self.chelsea.pk},
            status.HTTP_200_OK,
        )

    def test_allow_season_change_without_fixtures(self):
        self.assert_reassignment(
            {"season": self.previous_season.pk},
            status.HTTP_200_OK,
        )

    def test_reject_club_change_with_regular_fixtures(self):
        self.create_fixture()

        self.assert_reassignment(
            {"club": self.chelsea.pk},
            status.HTTP_400_BAD_REQUEST,
            "club",
        )

    def test_reject_season_change_with_regular_fixtures(self):
        self.create_fixture()

        self.assert_reassignment(
            {"season": self.previous_season.pk},
            status.HTTP_400_BAD_REQUEST,
            "season",
        )

    def test_reject_club_change_with_knockout_fixtures(self):
        tie = self.create_knockout_tie()
        self.create_fixture(knockout_tie=tie)

        self.assert_reassignment(
            {"club": self.chelsea.pk},
            status.HTTP_400_BAD_REQUEST,
            "club",
        )

    def test_reject_season_change_with_knockout_fixtures(self):
        tie = self.create_knockout_tie()
        self.create_fixture(knockout_tie=tie)

        self.assert_reassignment(
            {"season": self.previous_season.pk},
            status.HTTP_400_BAD_REQUEST,
            "season",
        )

    def test_reject_club_change_with_unscheduled_tie(self):
        self.create_knockout_tie()

        self.assert_reassignment(
            {"club": self.chelsea.pk},
            status.HTTP_400_BAD_REQUEST,
            "club",
        )

    def test_reject_season_change_with_unscheduled_tie(self):
        self.create_knockout_tie()

        self.assert_reassignment(
            {"season": self.previous_season.pk},
            status.HTTP_400_BAD_REQUEST,
            "season",
        )

    def test_reject_away_club_reassignment(self):
        self.create_fixture(
            home=self.arsenal,
            away=self.liverpool,
        )

        self.assert_reassignment(
            {"club": self.chelsea.pk},
            status.HTTP_400_BAD_REQUEST,
            "club",
        )

    def test_allow_unchanged_registration_with_fixtures(self):
        self.create_fixture()

        self.assert_reassignment(
            {
                "club": self.liverpool.pk,
                "season": self.season.pk,
            },
            status.HTTP_200_OK,
        )

    def test_allow_club_change_with_other_season_fixtures(self):
        CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.liverpool,
        )

        CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.arsenal,
        )

        self.create_fixture(
            season=self.previous_season,
        )

        self.assert_reassignment(
            {"club": self.chelsea.pk},
            status.HTTP_200_OK,
        )

    def test_allow_club_change_with_unrelated_fixtures(self):
        # Use a separate club so the replacement registration
        # does not violate the unique season/club constraint.
        other_club = Club.objects.create(
            name="Manchester City",
            short_name="MCI",
            league=self.arsenal.league,
        )

        CompetitionEntry.objects.create(
            season=self.season,
            club=other_club,
        )

        self.create_fixture(
            home=self.arsenal,
            away=other_club,
        )

        self.assert_reassignment(
            {"club": self.chelsea.pk},
            status.HTTP_200_OK,
        )


class CompetitionEntryDeletionAPITests(TestCase):

    def setUp(self):
        CompetitionEntryReassignmentAPITests.setUp(self)

    def create_fixture(self, **kwargs):
        return CompetitionEntryReassignmentAPITests.create_fixture(
            self,
            **kwargs,
        )

    def create_knockout_tie(self):
        return CompetitionEntryReassignmentAPITests.create_knockout_tie(
            self,
        )

    def assert_deletion(self, expected_status):
        entry_id = self.entry.pk
        club_id = self.entry.club_id
        season_id = self.entry.season_id

        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            expected_status,
        )

        if expected_status == status.HTTP_204_NO_CONTENT:
            self.assertFalse(
                CompetitionEntry.objects.filter(
                    pk=entry_id,
                ).exists()
            )
        else:
            self.assertIn("entry", response.data)

            self.assertTrue(
                CompetitionEntry.objects.filter(
                    pk=entry_id,
                    club_id=club_id,
                    season_id=season_id,
                ).exists()
            )

        self.assertTrue(
            Club.objects.filter(pk=club_id).exists()
        )

        self.assertTrue(
            Season.objects.filter(pk=season_id).exists()
        )

    def test_allow_deletion_without_fixtures(self):
        self.assert_deletion(
            status.HTTP_204_NO_CONTENT,
        )

    def test_reject_deletion_with_scheduled_fixtures(self):
        fixture = self.create_fixture()

        self.assert_deletion(
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertTrue(
            Match.objects.filter(pk=fixture.pk).exists()
        )

    def test_reject_deletion_with_finished_fixtures(self):
        fixture = self.create_fixture()

        fixture.status = "FINISHED"
        fixture.home_score = 2
        fixture.away_score = 1
        fixture.save()

        self.assert_deletion(
            status.HTTP_400_BAD_REQUEST,
        )

        fixture.refresh_from_db()

        self.assertEqual(fixture.home_score, 2)
        self.assertEqual(fixture.away_score, 1)

    def test_reject_deletion_with_knockout_fixtures(self):
        tie = self.create_knockout_tie()

        fixture = self.create_fixture(
            knockout_tie=tie,
        )

        self.assert_deletion(
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertTrue(
            Match.objects.filter(pk=fixture.pk).exists()
        )

        self.assertTrue(
            KnockoutTie.objects.filter(pk=tie.pk).exists()
        )

    def test_reject_deletion_with_unscheduled_tie(self):
        tie = self.create_knockout_tie()

        self.assert_deletion(
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertTrue(
            KnockoutTie.objects.filter(pk=tie.pk).exists()
        )

    def test_reject_deletion_for_away_club(self):
        self.create_fixture(
            home=self.arsenal,
            away=self.liverpool,
        )

        self.assert_deletion(
            status.HTTP_400_BAD_REQUEST,
        )

    def test_allow_deletion_with_other_season_fixtures(self):
        CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.liverpool,
        )

        CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.arsenal,
        )

        fixture = self.create_fixture(
            season=self.previous_season,
        )

        self.assert_deletion(
            status.HTTP_204_NO_CONTENT,
        )

        self.assertTrue(
            Match.objects.filter(pk=fixture.pk).exists()
        )

    def test_allow_deletion_with_unrelated_fixtures(self):
        CompetitionEntry.objects.create(
            season=self.season,
            club=self.chelsea,
        )

        fixture = self.create_fixture(
            home=self.arsenal,
            away=self.chelsea,
        )

        self.assert_deletion(
            status.HTTP_204_NO_CONTENT,
        )

        self.assertTrue(
            Match.objects.filter(pk=fixture.pk).exists()
        )


class CompetitionEntryModelTests(TestCase):

    def setUp(self):
        CompetitionEntryAPITests.setUp(self)

    def test_string_representation(self):
        expected = (
            f"{self.liverpool.name} - "
            f"{self.season.competition.name} "
            f"({self.season.name})"
        )

        self.assertEqual(str(self.entry), expected)

    def test_verbose_name(self):
        self.assertEqual(
            CompetitionEntry._meta.verbose_name,
            "Competition Entry",
        )

    def test_joined_at_automatically_populated(self):
        self.assertEqual(
            self.entry.joined_at,
            date.today(),
        )

    def test_joined_at_preserved_after_update(self):
        original_joined_at = self.entry.joined_at

        self.entry.club = self.chelsea
        self.entry.save()

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.joined_at,
            original_joined_at,
        )

    def test_group_is_optional(self):
        self.assertIsNone(self.entry.group)

    def test_default_ordering_by_club_name(self):
        CompetitionEntry.objects.create(
            season=self.season,
            club=self.chelsea,
        )

        CompetitionEntry.objects.create(
            season=self.season,
            club=self.arsenal,
        )

        entries = CompetitionEntry.objects.filter(
            season=self.season,
        )

        self.assertEqual(
            list(entries.values_list("club__name", flat=True)),
            ["Arsenal", "Chelsea", "Liverpool"],
        )

    def test_model_allows_valid_group_assignment(self):
        group = CompetitionGroup.objects.create(
            season=self.season,
            name="Group A",
        )

        self.entry.group = group
        self.entry.save()

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.group_id,
            group.pk,
        )


class CompetitionEntryRelationshipTests(TestCase):

    def setUp(self):
        CompetitionEntryAPITests.setUp(self)

        self.group_a = CompetitionGroup.objects.create(
            season=self.season,
            name="Group A",
        )

        self.group_b = CompetitionGroup.objects.create(
            season=self.season,
            name="Group B",
        )

        self.entry.group = self.group_a
        self.entry.save(update_fields=["group"])

        self.arsenal_entry = CompetitionEntry.objects.create(
            season=self.season,
            club=self.arsenal,
            group=self.group_a,
        )

        self.chelsea_entry = CompetitionEntry.objects.create(
            season=self.season,
            club=self.chelsea,
            group=self.group_b,
        )

        self.previous_entry = CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.liverpool,
        )

    def test_forward_season_relationship(self):
        self.assertEqual(
            self.entry.season,
            self.season,
        )

    def test_forward_club_relationship(self):
        self.assertEqual(
            self.entry.club,
            self.liverpool,
        )

    def test_forward_group_relationship(self):
        self.assertEqual(
            self.entry.group,
            self.group_a,
        )

    def test_reverse_season_relationship(self):
        self.assertCountEqual(
            self.season.entries.all(),
            [
                self.entry,
                self.arsenal_entry,
                self.chelsea_entry,
            ],
        )

    def test_reverse_club_relationship(self):
        self.assertCountEqual(
            self.liverpool.competition_entries.all(),
            [
                self.entry,
                self.previous_entry,
            ],
        )

    def test_reverse_group_relationship(self):
        self.assertCountEqual(
            self.group_a.entries.all(),
            [
                self.entry,
                self.arsenal_entry,
            ],
        )

    def test_season_relationship_isolation(self):
        self.assertNotIn(
            self.previous_entry,
            self.season.entries.all(),
        )

        self.assertCountEqual(
            self.previous_season.entries.all(),
            [self.previous_entry],
        )

    def test_group_relationship_isolation(self):
        self.assertNotIn(
            self.chelsea_entry,
            self.group_a.entries.all(),
        )

        self.assertNotIn(
            self.previous_entry,
            self.group_a.entries.all(),
        )

        self.assertCountEqual(
            self.group_b.entries.all(),
            [self.chelsea_entry],
        )


from django.db.models.deletion import ProtectedError


class CompetitionEntryORMDeletionTests(TestCase):

    def setUp(self):
        CompetitionEntryAPITests.setUp(self)

    def create_group(self):
        return CompetitionGroup.objects.create(
            season=self.season,
            name="Group A",
        )

    def test_delete_ungrouped_entry_preserves_parents(self):
        entry_id = self.entry.pk

        self.entry.delete()

        self.assertFalse(
            CompetitionEntry.objects.filter(pk=entry_id).exists()
        )

        self.assertTrue(
            Club.objects.filter(pk=self.liverpool.pk).exists()
        )

        self.assertTrue(
            Season.objects.filter(pk=self.season.pk).exists()
        )

    def test_delete_grouped_entry_preserves_parents(self):
        group = self.create_group()

        self.entry.group = group
        self.entry.save(update_fields=["group"])

        entry_id = self.entry.pk

        self.entry.delete()

        self.assertFalse(
            CompetitionEntry.objects.filter(pk=entry_id).exists()
        )

        self.assertTrue(
            CompetitionGroup.objects.filter(pk=group.pk).exists()
        )

        self.assertTrue(
            Club.objects.filter(pk=self.liverpool.pk).exists()
        )

        self.assertTrue(
            Season.objects.filter(pk=self.season.pk).exists()
        )

    def test_delete_club_cascades_associated_entry(self):
        entry_id = self.entry.pk

        unrelated_entry = CompetitionEntry.objects.create(
            season=self.season,
            club=self.arsenal,
        )

        self.liverpool.delete()

        self.assertFalse(
            CompetitionEntry.objects.filter(pk=entry_id).exists()
        )

        self.assertTrue(
            CompetitionEntry.objects.filter(
                pk=unrelated_entry.pk,
            ).exists()
        )

        self.assertTrue(
            Season.objects.filter(pk=self.season.pk).exists()
        )

    def test_delete_club_cascades_multiple_registrations(self):
        club_id = self.liverpool.pk

        CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.liverpool,
        )

        self.assertEqual(
            CompetitionEntry.objects.filter(
                club_id=club_id,
            ).count(),
            2,
        )

        self.liverpool.delete()

        self.assertFalse(
            CompetitionEntry.objects.filter(
                club_id=club_id,
            ).exists()
        )

        self.assertTrue(
            Season.objects.filter(pk=self.season.pk).exists()
        )

        self.assertTrue(
            Season.objects.filter(
                pk=self.previous_season.pk,
            ).exists()
        )

    def test_delete_season_cascades_ungrouped_entries(self):
        season_id = self.season.pk

        CompetitionEntry.objects.create(
            season=self.season,
            club=self.arsenal,
        )

        previous_entry = CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.liverpool,
        )

        self.season.delete()

        self.assertFalse(
            CompetitionEntry.objects.filter(
                season_id=season_id,
            ).exists()
        )

        self.assertTrue(
            CompetitionEntry.objects.filter(
                pk=previous_entry.pk,
            ).exists()
        )

        self.assertTrue(
            Club.objects.filter(pk=self.liverpool.pk).exists()
        )

        self.assertTrue(
            Club.objects.filter(pk=self.arsenal.pk).exists()
        )

    def test_occupied_group_deletion_is_protected(self):
        group = self.create_group()

        self.entry.group = group
        self.entry.save(update_fields=["group"])

        with self.assertRaises(ProtectedError):
            group.delete()

        self.assertTrue(
            CompetitionGroup.objects.filter(pk=group.pk).exists()
        )

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.group_id,
            group.pk,
        )

    def test_empty_group_can_be_deleted(self):
        group = self.create_group()
        group_id = group.pk

        group.delete()

        self.assertFalse(
            CompetitionGroup.objects.filter(pk=group_id).exists()
        )

        self.assertTrue(
            CompetitionEntry.objects.filter(
                pk=self.entry.pk,
            ).exists()
        )

    def test_season_with_occupied_group_is_protected(self):
        group = self.create_group()

        self.entry.group = group
        self.entry.save(update_fields=["group"])

        with self.assertRaises(ProtectedError):
            self.season.delete()

        self.assertTrue(
            Season.objects.filter(pk=self.season.pk).exists()
        )

        self.assertTrue(
            CompetitionGroup.objects.filter(pk=group.pk).exists()
        )

        self.assertTrue(
            CompetitionEntry.objects.filter(
                pk=self.entry.pk,
            ).exists()
        )

    def test_current_orm_deletion_bypasses_fixture_protection(self):
        CompetitionEntry.objects.create(
            season=self.season,
            club=self.arsenal,
        )

        fixture = Match.objects.create(
            season=self.season,
            home_club=self.liverpool,
            away_club=self.arsenal,
            kickoff=timezone.now(),
            status="SCHEDULED",
        )

        entry_id = self.entry.pk

        self.entry.delete()

        self.assertFalse(
            CompetitionEntry.objects.filter(pk=entry_id).exists()
        )

        self.assertTrue(
            Match.objects.filter(pk=fixture.pk).exists()
        )


from unittest.mock import patch
from django.db import IntegrityError
from competitions.serializers import CompetitionEntrySerializer


class CompetitionEntryIntegrityAPITests(TestCase):

    def setUp(self):
        CompetitionEntryAPITests.setUp(self)

        self.client = staff_api_client(
            user=self.staff_user,
            raise_request_exception=False,
        )

        self.arsenal_entry = CompetitionEntry.objects.create(
            season=self.season,
            club=self.arsenal,
        )

        self.previous_entry = CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.liverpool,
        )

    def assert_duplicate_error(self, response):
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn(
            "non_field_errors",
            response.data,
        )

    def test_duplicate_create_database_integrity_error(self):
        original_count = CompetitionEntry.objects.count()

        with patch.object(
            CompetitionEntrySerializer,
            "run_validators",
            return_value=None,
        ):
            response = self.client.post(
                self.list_url,
                {
                    "season": self.season.pk,
                    "club": self.liverpool.pk,
                },
                format="json",
            )

        self.assert_duplicate_error(response)

        self.assertEqual(
            CompetitionEntry.objects.count(),
            original_count,
        )

    def test_duplicate_patch_club_database_integrity_error(self):
        original_club_id = self.entry.club_id

        with patch.object(
            CompetitionEntrySerializer,
            "run_validators",
            return_value=None,
        ):
            response = self.client.patch(
                self.detail_url,
                {"club": self.arsenal.pk},
                format="json",
            )

        self.assert_duplicate_error(response)

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.club_id,
            original_club_id,
        )

    def test_duplicate_patch_season_database_integrity_error(self):
        original_season_id = self.entry.season_id

        with patch.object(
            CompetitionEntrySerializer,
            "run_validators",
            return_value=None,
        ):
            response = self.client.patch(
                self.detail_url,
                {"season": self.previous_season.pk},
                format="json",
            )

        self.assert_duplicate_error(response)

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.season_id,
            original_season_id,
        )

    def test_duplicate_put_database_integrity_error(self):
        original_club_id = self.entry.club_id
        original_season_id = self.entry.season_id

        with patch.object(
            CompetitionEntrySerializer,
            "run_validators",
            return_value=None,
        ):
            response = self.client.put(
                self.detail_url,
                {
                    "season": self.season.pk,
                    "club": self.arsenal.pk,
                    "group": None,
                },
                format="json",
            )

        self.assert_duplicate_error(response)

        self.entry.refresh_from_db()

        self.assertEqual(
            self.entry.club_id,
            original_club_id,
        )

        self.assertEqual(
            self.entry.season_id,
            original_season_id,
        )

    def test_unexpected_integrity_error_is_not_misclassified(self):
        original_count = CompetitionEntry.objects.count()

        with patch.object(
            CompetitionEntrySerializer,
            "save",
            side_effect=IntegrityError(
                "Unexpected database integrity error"
            ),
        ):
            response = self.client.post(
                self.list_url,
                {
                    "season": self.season.pk,
                    "club": self.chelsea.pk,
                },
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

        self.assertEqual(
            CompetitionEntry.objects.count(),
            original_count,
        )


from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.db import close_old_connections, connections
from django.test import TransactionTestCase


class CompetitionEntryCreationConcurrencyTests(TransactionTestCase):

    def setUp(self):
        CompetitionEntryAPITests.setUp(self)

    def concurrent_create(self, payloads):
        barrier = Barrier(2)

        original_validate = CompetitionEntrySerializer.validate

        def synchronized_validate(serializer, attrs):
            validated = original_validate(serializer, attrs)

            barrier.wait(timeout=10)

            return validated

        def send_request(payload):
            close_old_connections()

            try:
                client = staff_api_client(
                    user=self.staff_user,
                    raise_request_exception=False,
                )

                response = client.post(
                    self.list_url,
                    payload,
                    format="json",
                )

                return (
                    response.status_code,
                    getattr(response, "data", None),
                )

            finally:
                connections.close_all()

        with patch.object(
            CompetitionEntrySerializer,
            "validate",
            synchronized_validate,
        ):
            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = [
                    executor.submit(send_request, payload)
                    for payload in payloads
                ]

                return [
                    future.result(timeout=30)
                    for future in futures
                ]

    def test_concurrent_duplicate_registration(self):
        original_count = CompetitionEntry.objects.count()

        payload = {
            "season": self.season.pk,
            "club": self.chelsea.pk,
        }

        results = self.concurrent_create([
            payload.copy(),
            payload.copy(),
        ])

        self.assertCountEqual(
            [result[0] for result in results],
            [
                status.HTTP_201_CREATED,
                status.HTTP_400_BAD_REQUEST,
            ],
        )

        for response_status, data in results:
            if response_status == status.HTTP_400_BAD_REQUEST:
                self.assertIn("non_field_errors", data)

                self.assertEqual(
                    str(data["non_field_errors"][0]),
                    "This club is already registered "
                    "for this season.",
                )

        self.assertEqual(
            CompetitionEntry.objects.filter(
                season=self.season,
                club=self.chelsea,
            ).count(),
            1,
        )

        self.assertEqual(
            CompetitionEntry.objects.count(),
            original_count + 1,
        )

    def test_concurrent_different_clubs_same_season(self):
        original_count = CompetitionEntry.objects.count()

        results = self.concurrent_create([
            {
                "season": self.season.pk,
                "club": self.arsenal.pk,
            },
            {
                "season": self.season.pk,
                "club": self.chelsea.pk,
            },
        ])

        self.assertCountEqual(
            [result[0] for result in results],
            [
                status.HTTP_201_CREATED,
                status.HTTP_201_CREATED,
            ],
        )

        self.assertTrue(
            CompetitionEntry.objects.filter(
                season=self.season,
                club=self.arsenal,
            ).exists(),
        )

        self.assertTrue(
            CompetitionEntry.objects.filter(
                season=self.season,
                club=self.chelsea,
            ).exists(),
        )

        self.assertEqual(
            CompetitionEntry.objects.count(),
            original_count + 2,
        )

    def test_concurrent_same_club_different_seasons(self):
        original_count = CompetitionEntry.objects.count()

        results = self.concurrent_create([
            {
                "season": self.season.pk,
                "club": self.chelsea.pk,
            },
            {
                "season": self.previous_season.pk,
                "club": self.chelsea.pk,
            },
        ])

        self.assertCountEqual(
            [result[0] for result in results],
            [
                status.HTTP_201_CREATED,
                status.HTTP_201_CREATED,
            ],
        )

        self.assertTrue(
            CompetitionEntry.objects.filter(
                season=self.season,
                club=self.chelsea,
            ).exists(),
        )

        self.assertTrue(
            CompetitionEntry.objects.filter(
                season=self.previous_season,
                club=self.chelsea,
            ).exists(),
        )

        self.assertEqual(
            CompetitionEntry.objects.count(),
            original_count + 2,
        )


class CompetitionEntryUpdateConcurrencyTests(TransactionTestCase):

    def setUp(self):
        CompetitionEntryAPITests.setUp(self)

        self.arsenal_entry = CompetitionEntry.objects.create(
            season=self.season,
            club=self.arsenal,
        )

    def concurrent_update(self, requests):
        barrier = Barrier(2)

        original_validate = CompetitionEntrySerializer.validate

        def synchronized_validate(serializer, attrs):
            validated = original_validate(serializer, attrs)

            barrier.wait(timeout=10)

            return validated

        def send_request(request):
            method, entry_id, payload = request

            close_old_connections()

            try:
                client = staff_api_client(
                    user=self.staff_user,
                    raise_request_exception=False,
                )

                url = reverse(
                    "competition-entry-detail",
                    args=[entry_id],
                )

                response = getattr(client, method)(
                    url,
                    payload,
                    format="json",
                )

                return (
                    response.status_code,
                    getattr(response, "data", None),
                )

            finally:
                connections.close_all()

        with patch.object(
            CompetitionEntrySerializer,
            "validate",
            synchronized_validate,
        ):
            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = [
                    executor.submit(send_request, request)
                    for request in requests
                ]

                return [
                    future.result(timeout=30)
                    for future in futures
                ]

    def assert_conflicting_updates(self, results):
        self.assertCountEqual(
            [result[0] for result in results],
            [
                status.HTTP_200_OK,
                status.HTTP_400_BAD_REQUEST,
            ],
        )

        for response_status, data in results:
            if response_status == status.HTTP_400_BAD_REQUEST:
                self.assertIn("non_field_errors", data)

                self.assertEqual(
                    str(data["non_field_errors"][0]),
                    "This club is already registered "
                    "for this season.",
                )

    def test_concurrent_patch_duplicate_club(self):
        original_count = CompetitionEntry.objects.count()

        entries = [self.entry, self.arsenal_entry]

        original_clubs = [
            entry.club_id for entry in entries
        ]

        results = self.concurrent_update([
            (
                "patch",
                self.entry.pk,
                {"club": self.chelsea.pk},
            ),
            (
                "patch",
                self.arsenal_entry.pk,
                {"club": self.chelsea.pk},
            ),
        ])

        self.assert_conflicting_updates(results)

        for entry, original_club, result in zip(
            entries, original_clubs, results
        ):
            entry.refresh_from_db()

            expected_club = (
                self.chelsea.pk
                if result[0] == status.HTTP_200_OK
                else original_club
            )

            self.assertEqual(entry.club_id, expected_club)
            self.assertEqual(entry.season_id, self.season.pk)

        self.assertEqual(
            CompetitionEntry.objects.filter(
                season=self.season,
                club=self.chelsea,
            ).count(),
            1,
        )

        self.assertEqual(
            CompetitionEntry.objects.count(),
            original_count,
        )

    def test_concurrent_patch_duplicate_season(self):
        previous_entry = CompetitionEntry.objects.create(
            season=self.previous_season,
            club=self.liverpool,
        )

        target_season = Season.objects.create(
            competition=self.season.competition,
            name="2027/28",
            start_date=date(2027, 8, 14),
            end_date=date(2028, 5, 21),
            is_current=False,
        )

        original_count = CompetitionEntry.objects.count()

        entries = [self.entry, previous_entry]

        original_seasons = [
            entry.season_id for entry in entries
        ]

        results = self.concurrent_update([
            (
                "patch",
                self.entry.pk,
                {"season": target_season.pk},
            ),
            (
                "patch",
                previous_entry.pk,
                {"season": target_season.pk},
            ),
        ])

        self.assert_conflicting_updates(results)

        for entry, original_season, result in zip(
            entries, original_seasons, results
        ):
            entry.refresh_from_db()

            expected_season = (
                target_season.pk
                if result[0] == status.HTTP_200_OK
                else original_season
            )

            self.assertEqual(
                entry.season_id,
                expected_season,
            )

            self.assertEqual(
                entry.club_id,
                self.liverpool.pk,
            )

        self.assertEqual(
            CompetitionEntry.objects.filter(
                season=target_season,
                club=self.liverpool,
            ).count(),
            1,
        )

        self.assertEqual(
            CompetitionEntry.objects.count(),
            original_count,
        )

    def test_concurrent_put_duplicate_registration(self):
        original_count = CompetitionEntry.objects.count()

        entries = [self.entry, self.arsenal_entry]

        original_clubs = [
            entry.club_id for entry in entries
        ]

        payload = {
            "season": self.season.pk,
            "club": self.chelsea.pk,
            "group": None,
        }

        results = self.concurrent_update([
            ("put", self.entry.pk, payload.copy()),
            ("put", self.arsenal_entry.pk, payload.copy()),
        ])

        self.assert_conflicting_updates(results)

        for entry, original_club, result in zip(
            entries, original_clubs, results
        ):
            entry.refresh_from_db()

            expected_club = (
                self.chelsea.pk
                if result[0] == status.HTTP_200_OK
                else original_club
            )

            self.assertEqual(entry.club_id, expected_club)
            self.assertEqual(entry.season_id, self.season.pk)
            self.assertIsNone(entry.group_id)

        self.assertEqual(
            CompetitionEntry.objects.filter(
                season=self.season,
                club=self.chelsea,
            ).count(),
            1,
        )

        self.assertEqual(
            CompetitionEntry.objects.count(),
            original_count,
        )

    def test_concurrent_non_conflicting_updates(self):
        original_count = CompetitionEntry.objects.count()

        results = self.concurrent_update([
            (
                "patch",
                self.entry.pk,
                {"season": self.previous_season.pk},
            ),
            (
                "patch",
                self.arsenal_entry.pk,
                {"season": self.previous_season.pk},
            ),
        ])

        self.assertCountEqual(
            [result[0] for result in results],
            [
                status.HTTP_200_OK,
                status.HTTP_200_OK,
            ],
        )

        self.entry.refresh_from_db()
        self.arsenal_entry.refresh_from_db()

        self.assertEqual(
            self.entry.season_id,
            self.previous_season.pk,
        )

        self.assertEqual(
            self.arsenal_entry.season_id,
            self.previous_season.pk,
        )

        self.assertEqual(
            self.entry.club_id,
            self.liverpool.pk,
        )

        self.assertEqual(
            self.arsenal_entry.club_id,
            self.arsenal.pk,
        )

        self.assertEqual(
            CompetitionEntry.objects.count(),
            original_count,
        )
