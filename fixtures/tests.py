from django.test import TestCase

# Create your tests here.

from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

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
from fixtures.models import Match


class FixtureAPITests(TestCase):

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
            city="Liverpool",
            stadium_name="Anfield",
        )

        self.arsenal = Club.objects.create(
            name="Arsenal",
            short_name="ARS",
            league=self.league,
            city="London",
            stadium_name="Emirates Stadium",
        )

        self.chelsea = Club.objects.create(
            name="Chelsea",
            short_name="CHE",
            league=self.league,
            city="London",
            stadium_name="Stamford Bridge",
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

        for club in (
            self.liverpool,
            self.arsenal,
            self.chelsea,
        ):
            CompetitionEntry.objects.create(
                season=self.season,
                club=club,
            )

        self.kickoff = (
            timezone.now() + timedelta(days=7)
        )

        self.fixture = Match.objects.create(
            league=self.league,
            season=self.season,
            home_club=self.liverpool,
            away_club=self.arsenal,
            kickoff=self.kickoff,
            status=Match.MatchStatus.SCHEDULED,
            matchweek=1,
        )

        self.list_url = reverse("fixture-list")

        self.detail_url = reverse(
            "fixture-detail",
            args=[self.fixture.pk],
        )

    def test_get_fixtures(self):
        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)

        self.assertEqual(
            response.data[0]["id"],
            self.fixture.pk,
        )

    def test_get_fixture_by_id(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["home_club"],
            self.liverpool.pk,
        )

        self.assertEqual(
            response.data["away_club"],
            self.arsenal.pk,
        )

        self.assertEqual(
            response.data["season"],
            self.season.pk,
        )

    def test_create_fixture(self):
        original_count = Match.objects.count()

        payload = {
            "league": self.league.pk,
            "season": self.season.pk,
            "home_club": self.arsenal.pk,
            "away_club": self.chelsea.pk,
            "kickoff": self.kickoff.isoformat(),
            "status": "SCHEDULED",
            "matchweek": 2,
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

        self.assertEqual(
            Match.objects.count(),
            original_count + 1,
        )

        fixture = Match.objects.get(
            pk=response.data["id"],
        )

        self.assertEqual(
            fixture.home_club_id,
            self.arsenal.pk,
        )

        self.assertEqual(
            fixture.away_club_id,
            self.chelsea.pk,
        )

        self.assertEqual(fixture.matchweek, 2)

        self.assertEqual(
            fixture.status,
            Match.MatchStatus.SCHEDULED,
        )

    def test_put_fixture(self):
        original_count = Match.objects.count()

        new_kickoff = (
            self.kickoff + timedelta(days=7)
        )

        payload = {
            "league": self.league.pk,
            "season": self.season.pk,
            "home_club": self.liverpool.pk,
            "away_club": self.chelsea.pk,
            "kickoff": new_kickoff.isoformat(),
            "status": "SCHEDULED",
            "matchweek": 2,
            "home_score": None,
            "away_score": None,
            "home_penalties": None,
            "away_penalties": None,
            "knockout_tie": None,
            "leg": None,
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

        self.fixture.refresh_from_db()

        self.assertEqual(
            self.fixture.away_club_id,
            self.chelsea.pk,
        )

        self.assertEqual(
            self.fixture.home_club_id,
            self.liverpool.pk,
        )

        self.assertEqual(
            self.fixture.kickoff,
            new_kickoff,
        )

        self.assertEqual(self.fixture.matchweek, 2)

        self.assertEqual(
            Match.objects.count(),
            original_count,
        )

    def test_patch_fixture(self):
        response = self.client.patch(
            self.detail_url,
            {"matchweek": 3},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.fixture.refresh_from_db()

        self.assertEqual(self.fixture.matchweek, 3)

        self.assertEqual(
            self.fixture.home_club_id,
            self.liverpool.pk,
        )

        self.assertEqual(
            self.fixture.away_club_id,
            self.arsenal.pk,
        )

        self.assertEqual(
            self.fixture.season_id,
            self.season.pk,
        )

        self.assertEqual(
            self.fixture.kickoff,
            self.kickoff,
        )

    def test_delete_fixture(self):
        original_count = Match.objects.count()

        response = self.client.delete(
            self.detail_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Match.objects.filter(
                pk=self.fixture.pk,
            ).exists()
        )

        self.assertEqual(
            Match.objects.count(),
            original_count - 1,
        )

        self.assertTrue(
            Club.objects.filter(
                pk=self.liverpool.pk,
            ).exists()
        )

        self.assertTrue(
            Club.objects.filter(
                pk=self.arsenal.pk,
            ).exists()
        )

        self.assertTrue(
            Season.objects.filter(
                pk=self.season.pk,
            ).exists()
        )

        self.assertEqual(
            CompetitionEntry.objects.filter(
                season=self.season,
            ).count(),
            3,
        )

    def test_get_nonexistent_fixture(self):
        url = reverse(
            "fixture-detail",
            args=[999999],
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )


class FixtureRequiredFieldTests(TestCase):

    def setUp(self):
        FixtureAPITests.setUp(self)

        self.payload = {
            "league": self.league.pk,
            "season": self.season.pk,
            "home_club": self.arsenal.pk,
            "away_club": self.chelsea.pk,
            "kickoff": self.kickoff.isoformat(),
            "status": "SCHEDULED",
            "matchweek": 2,
        }

    def assert_invalid_fixture(
        self,
        payload,
        field,
        expected_message=None,
    ):
        original_count = Match.objects.count()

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

        if expected_message is not None:
            self.assertEqual(
                str(response.data[field][0]),
                expected_message,
            )

        self.assertEqual(
            Match.objects.count(),
            original_count,
        )

    def test_missing_home_club(self):
        payload = self.payload.copy()
        payload.pop("home_club")

        self.assert_invalid_fixture(
            payload,
            "home_club",
        )

    def test_null_home_club(self):
        payload = self.payload.copy()
        payload["home_club"] = None

        self.assert_invalid_fixture(
            payload,
            "home_club",
        )

    def test_nonexistent_home_club(self):
        payload = self.payload.copy()
        payload["home_club"] = 999999

        self.assert_invalid_fixture(
            payload,
            "home_club",
        )

    def test_missing_away_club(self):
        payload = self.payload.copy()
        payload.pop("away_club")

        self.assert_invalid_fixture(
            payload,
            "away_club",
        )

    def test_null_away_club(self):
        payload = self.payload.copy()
        payload["away_club"] = None

        self.assert_invalid_fixture(
            payload,
            "away_club",
        )

    def test_nonexistent_away_club(self):
        payload = self.payload.copy()
        payload["away_club"] = 999999

        self.assert_invalid_fixture(
            payload,
            "away_club",
        )

    def test_identical_home_and_away_clubs(self):
        payload = self.payload.copy()
        payload["away_club"] = payload["home_club"]

        self.assert_invalid_fixture(
            payload,
            "away_club",
            "A club cannot play against itself.",
        )

    def test_missing_kickoff(self):
        payload = self.payload.copy()
        payload.pop("kickoff")

        self.assert_invalid_fixture(
            payload,
            "kickoff",
        )

    def test_null_kickoff(self):
        payload = self.payload.copy()
        payload["kickoff"] = None

        self.assert_invalid_fixture(
            payload,
            "kickoff",
        )

    def test_invalid_kickoff_datetime(self):
        payload = self.payload.copy()
        payload["kickoff"] = "invalid-datetime"

        self.assert_invalid_fixture(
            payload,
            "kickoff",
        )


class FixtureOptionalRelationshipTests(TestCase):

    def setUp(self):
        FixtureRequiredFieldTests.setUp(self)

    def assert_valid_fixture(self, payload):
        original_count = Match.objects.count()

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            Match.objects.count(),
            original_count + 1,
        )

        fixture = Match.objects.get(
            pk=response.data["id"],
        )

        self.assertEqual(
            fixture.home_club_id,
            self.arsenal.pk,
        )

        self.assertEqual(
            fixture.away_club_id,
            self.chelsea.pk,
        )

        return fixture

    def assert_invalid_fixture(self, payload, field):
        FixtureRequiredFieldTests.assert_invalid_fixture(
            self,
            payload,
            field,
        )

    def test_league_omitted(self):
        payload = self.payload.copy()
        payload.pop("league")

        fixture = self.assert_valid_fixture(payload)

        self.assertIsNone(fixture.league_id)

        self.assertEqual(
            fixture.season_id,
            self.season.pk,
        )

    def test_league_explicitly_null(self):
        payload = self.payload.copy()
        payload["league"] = None

        fixture = self.assert_valid_fixture(payload)

        self.assertIsNone(fixture.league_id)

        self.assertEqual(
            fixture.season_id,
            self.season.pk,
        )

    def test_valid_league(self):
        fixture = self.assert_valid_fixture(
            self.payload.copy(),
        )

        self.assertEqual(
            fixture.league_id,
            self.league.pk,
        )

    def test_nonexistent_league(self):
        payload = self.payload.copy()
        payload["league"] = 999999

        self.assert_invalid_fixture(
            payload,
            "league",
        )

    def test_season_omitted(self):
        payload = self.payload.copy()
        payload.pop("season")

        fixture = self.assert_valid_fixture(payload)

        self.assertIsNone(fixture.season_id)

        self.assertEqual(
            fixture.league_id,
            self.league.pk,
        )

    def test_season_explicitly_null(self):
        payload = self.payload.copy()
        payload["season"] = None

        fixture = self.assert_valid_fixture(payload)

        self.assertIsNone(fixture.season_id)

        self.assertEqual(
            fixture.league_id,
            self.league.pk,
        )

    def test_valid_season(self):
        fixture = self.assert_valid_fixture(
            self.payload.copy(),
        )

        self.assertEqual(
            fixture.season_id,
            self.season.pk,
        )

    def test_nonexistent_season(self):
        payload = self.payload.copy()
        payload["season"] = 999999

        self.assert_invalid_fixture(
            payload,
            "season",
        )

    def test_league_and_season_omitted(self):
        payload = self.payload.copy()
        payload.pop("league")
        payload.pop("season")

        fixture = self.assert_valid_fixture(payload)

        self.assertIsNone(fixture.league_id)
        self.assertIsNone(fixture.season_id)

    def test_league_and_season_explicitly_null(self):
        payload = self.payload.copy()
        payload["league"] = None
        payload["season"] = None

        fixture = self.assert_valid_fixture(payload)

        self.assertIsNone(fixture.league_id)
        self.assertIsNone(fixture.season_id)


class FixtureMatchweekTests(TestCase):

    def setUp(self):
        FixtureRequiredFieldTests.setUp(self)

    def assert_valid_matchweek(
        self,
        payload,
        expected_matchweek,
    ):
        fixture = (
            FixtureOptionalRelationshipTests
            .assert_valid_fixture(self, payload)
        )

        self.assertEqual(
            fixture.matchweek,
            expected_matchweek,
        )

    def assert_invalid_matchweek(self, payload):
        FixtureRequiredFieldTests.assert_invalid_fixture(
            self,
            payload,
            "matchweek",
        )

    def test_matchweek_omitted(self):
        payload = self.payload.copy()
        payload.pop("matchweek")

        self.assert_valid_matchweek(
            payload,
            None,
        )

    def test_matchweek_explicitly_null(self):
        payload = self.payload.copy()
        payload["matchweek"] = None

        self.assert_valid_matchweek(
            payload,
            None,
        )

    def test_valid_first_matchweek(self):
        payload = self.payload.copy()
        payload["matchweek"] = 1

        self.assert_valid_matchweek(
            payload,
            1,
        )

    def test_valid_matchweek_38(self):
        payload = self.payload.copy()
        payload["matchweek"] = 38

        self.assert_valid_matchweek(
            payload,
            38,
        )

    def test_currently_allows_zero_matchweek(self):
        payload = self.payload.copy()
        payload["matchweek"] = 0

        self.assert_valid_matchweek(
            payload,
            0,
        )

    def test_negative_matchweek(self):
        payload = self.payload.copy()
        payload["matchweek"] = -1

        self.assert_invalid_matchweek(payload)

    def test_non_numeric_matchweek(self):
        payload = self.payload.copy()
        payload["matchweek"] = "invalid"

        self.assert_invalid_matchweek(payload)

    def test_fractional_matchweek(self):
        payload = self.payload.copy()
        payload["matchweek"] = 1.5

        self.assert_invalid_matchweek(payload)


class FixtureUpdateValidationTests(TestCase):

    def setUp(self):
        FixtureRequiredFieldTests.setUp(self)

        self.update_payload = {
            "league": self.league.pk,
            "season": self.season.pk,
            "home_club": self.liverpool.pk,
            "away_club": self.arsenal.pk,
            "kickoff": self.kickoff.isoformat(),
            "status": "SCHEDULED",
            "matchweek": 1,
        }

    def fixture_snapshot(self):
        return Match.objects.filter(
            pk=self.fixture.pk,
        ).values().get()

    def assert_invalid_update(
        self,
        method,
        payload,
        field,
        expected_message=None,
    ):
        original_fixture = self.fixture_snapshot()
        original_count = Match.objects.count()

        request = getattr(self.client, method)

        response = request(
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

        if expected_message is not None:
            self.assertEqual(
                str(response.data[field][0]),
                expected_message,
            )

        self.assertEqual(
            Match.objects.count(),
            original_count,
        )

        self.assertEqual(
            self.fixture_snapshot(),
            original_fixture,
        )

    def assert_valid_null_update(self, field):
        original_fixture = self.fixture_snapshot()
        original_count = Match.objects.count()

        response = self.client.patch(
            self.detail_url,
            {field: None},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        database_field = {
            "league": "league_id",
            "season": "season_id",
            "matchweek": "matchweek",
        }[field]

        original_fixture[database_field] = None

        self.assertEqual(
            self.fixture_snapshot(),
            original_fixture,
        )

        self.assertEqual(
            Match.objects.count(),
            original_count,
        )

    def test_patch_nonexistent_home_club(self):
        self.assert_invalid_update(
            "patch",
            {"home_club": 999999},
            "home_club",
        )

    def test_patch_nonexistent_away_club(self):
        self.assert_invalid_update(
            "patch",
            {"away_club": 999999},
            "away_club",
        )

    def test_patch_null_home_club(self):
        self.assert_invalid_update(
            "patch",
            {"home_club": None},
            "home_club",
        )

    def test_patch_null_away_club(self):
        self.assert_invalid_update(
            "patch",
            {"away_club": None},
            "away_club",
        )

    def test_patch_home_club_to_away_club(self):
        self.assert_invalid_update(
            "patch",
            {"home_club": self.arsenal.pk},
            "away_club",
            "A club cannot play against itself.",
        )

    def test_patch_away_club_to_home_club(self):
        self.assert_invalid_update(
            "patch",
            {"away_club": self.liverpool.pk},
            "away_club",
            "A club cannot play against itself.",
        )

    def test_patch_invalid_kickoff(self):
        self.assert_invalid_update(
            "patch",
            {"kickoff": "invalid-datetime"},
            "kickoff",
        )

    def test_patch_null_kickoff(self):
        self.assert_invalid_update(
            "patch",
            {"kickoff": None},
            "kickoff",
        )

    def test_patch_nonexistent_league(self):
        self.assert_invalid_update(
            "patch",
            {"league": 999999},
            "league",
        )

    def test_patch_nonexistent_season(self):
        self.assert_invalid_update(
            "patch",
            {"season": 999999},
            "season",
        )

    def test_patch_negative_matchweek(self):
        self.assert_invalid_update(
            "patch",
            {"matchweek": -1},
            "matchweek",
        )

    def test_patch_league_to_null(self):
        self.assert_valid_null_update("league")

    def test_patch_season_to_null(self):
        self.assert_valid_null_update("season")

    def test_patch_matchweek_to_null(self):
        self.assert_valid_null_update("matchweek")

    def test_put_missing_home_club(self):
        payload = self.update_payload.copy()
        payload.pop("home_club")

        self.assert_invalid_update(
            "put",
            payload,
            "home_club",
        )

    def test_put_missing_away_club(self):
        payload = self.update_payload.copy()
        payload.pop("away_club")

        self.assert_invalid_update(
            "put",
            payload,
            "away_club",
        )

    def test_put_missing_kickoff(self):
        payload = self.update_payload.copy()
        payload.pop("kickoff")

        self.assert_invalid_update(
            "put",
            payload,
            "kickoff",
        )

    def test_put_identical_clubs(self):
        payload = self.update_payload.copy()
        payload["away_club"] = payload["home_club"]

        self.assert_invalid_update(
            "put",
            payload,
            "away_club",
            "A club cannot play against itself.",
        )


class FixtureStatusTests(TestCase):

    def setUp(self):
        FixtureRequiredFieldTests.setUp(self)

    def assert_valid_status(
        self,
        payload,
        expected_status,
    ):
        fixture = (
            FixtureOptionalRelationshipTests
            .assert_valid_fixture(self, payload)
        )

        self.assertEqual(
            fixture.status,
            expected_status,
        )

        return fixture

    def assert_invalid_status(self, payload):
        FixtureRequiredFieldTests.assert_invalid_fixture(
            self,
            payload,
            "status",
        )

    def test_status_omitted_defaults_to_scheduled(self):
        payload = self.payload.copy()
        payload.pop("status")

        self.assert_valid_status(
            payload,
            Match.MatchStatus.SCHEDULED,
        )

    def test_scheduled_status(self):
        payload = self.payload.copy()
        payload["status"] = "SCHEDULED"

        self.assert_valid_status(
            payload,
            Match.MatchStatus.SCHEDULED,
        )

    def test_live_status(self):
        payload = self.payload.copy()
        payload["status"] = "LIVE"

        self.assert_valid_status(
            payload,
            Match.MatchStatus.LIVE,
        )

    def test_finished_status_with_scores(self):
        payload = self.payload.copy()
        payload.update({
            "status": "FINISHED",
            "home_score": 2,
            "away_score": 1,
        })

        fixture = self.assert_valid_status(
            payload,
            Match.MatchStatus.FINISHED,
        )

        self.assertEqual(fixture.home_score, 2)
        self.assertEqual(fixture.away_score, 1)

    def test_postponed_status(self):
        payload = self.payload.copy()
        payload["status"] = "POSTPONED"

        self.assert_valid_status(
            payload,
            Match.MatchStatus.POSTPONED,
        )

    def test_cancelled_status(self):
        payload = self.payload.copy()
        payload["status"] = "CANCELLED"

        self.assert_valid_status(
            payload,
            Match.MatchStatus.CANCELLED,
        )

    def test_unsupported_status(self):
        payload = self.payload.copy()
        payload["status"] = "INVALID"

        self.assert_invalid_status(payload)

    def test_lowercase_status(self):
        payload = self.payload.copy()
        payload["status"] = "scheduled"

        self.assert_invalid_status(payload)

    def test_empty_status(self):
        payload = self.payload.copy()
        payload["status"] = ""

        self.assert_invalid_status(payload)

    def test_null_status(self):
        payload = self.payload.copy()
        payload["status"] = None

        self.assert_invalid_status(payload)


class FixtureScoreTests(TestCase):

    def setUp(self):
        FixtureRequiredFieldTests.setUp(self)

    def assert_valid_scores(
        self,
        payload,
        expected_home,
        expected_away,
    ):
        fixture = (
            FixtureOptionalRelationshipTests
            .assert_valid_fixture(self, payload)
        )

        self.assertEqual(
            fixture.home_score,
            expected_home,
        )

        self.assertEqual(
            fixture.away_score,
            expected_away,
        )

        return fixture

    def assert_invalid_score(self, payload, field):
        FixtureRequiredFieldTests.assert_invalid_fixture(
            self,
            payload,
            field,
        )

    def test_scores_omitted(self):
        payload = self.payload.copy()

        self.assert_valid_scores(
            payload,
            None,
            None,
        )

    def test_scores_explicitly_null(self):
        payload = self.payload.copy()
        payload.update({
            "home_score": None,
            "away_score": None,
        })

        self.assert_valid_scores(
            payload,
            None,
            None,
        )

    def test_valid_home_win(self):
        payload = self.payload.copy()
        payload.update({
            "status": "FINISHED",
            "home_score": 3,
            "away_score": 1,
        })

        self.assert_valid_scores(payload, 3, 1)

    def test_valid_away_win(self):
        payload = self.payload.copy()
        payload.update({
            "status": "FINISHED",
            "home_score": 1,
            "away_score": 3,
        })

        self.assert_valid_scores(payload, 1, 3)

    def test_valid_scoring_draw(self):
        payload = self.payload.copy()
        payload.update({
            "status": "FINISHED",
            "home_score": 2,
            "away_score": 2,
        })

        self.assert_valid_scores(payload, 2, 2)

    def test_goalless_draw(self):
        payload = self.payload.copy()
        payload.update({
            "status": "FINISHED",
            "home_score": 0,
            "away_score": 0,
        })

        self.assert_valid_scores(payload, 0, 0)

    def test_zero_home_score(self):
        payload = self.payload.copy()
        payload.update({
            "status": "FINISHED",
            "home_score": 0,
            "away_score": 2,
        })

        self.assert_valid_scores(payload, 0, 2)

    def test_zero_away_score(self):
        payload = self.payload.copy()
        payload.update({
            "status": "FINISHED",
            "home_score": 2,
            "away_score": 0,
        })

        self.assert_valid_scores(payload, 2, 0)

    def test_negative_home_score(self):
        payload = self.payload.copy()
        payload.update({
            "home_score": -1,
            "away_score": 0,
        })

        self.assert_invalid_score(
            payload,
            "home_score",
        )

    def test_negative_away_score(self):
        payload = self.payload.copy()
        payload.update({
            "home_score": 0,
            "away_score": -1,
        })

        self.assert_invalid_score(
            payload,
            "away_score",
        )

    def test_non_numeric_home_score(self):
        payload = self.payload.copy()
        payload.update({
            "home_score": "invalid",
            "away_score": 0,
        })

        self.assert_invalid_score(
            payload,
            "home_score",
        )

    def test_non_numeric_away_score(self):
        payload = self.payload.copy()
        payload.update({
            "home_score": 0,
            "away_score": "invalid",
        })

        self.assert_invalid_score(
            payload,
            "away_score",
        )

    def test_fractional_home_score(self):
        payload = self.payload.copy()
        payload.update({
            "home_score": 1.5,
            "away_score": 0,
        })

        self.assert_invalid_score(
            payload,
            "home_score",
        )

    def test_fractional_away_score(self):
        payload = self.payload.copy()
        payload.update({
            "home_score": 0,
            "away_score": 1.5,
        })

        self.assert_invalid_score(
            payload,
            "away_score",
        )


class FixtureFinishedScoreTests(TestCase):

    def setUp(self):
        FixtureRequiredFieldTests.setUp(self)

        self.payload["status"] = "FINISHED"

    def assert_incomplete_finished_match(self, payload):
        FixtureRequiredFieldTests.assert_invalid_fixture(
            self,
            payload,
            "status",
            (
                "A finished match must have "
                "both home and away scores."
            ),
        )

    def test_finished_match_without_scores(self):
        payload = self.payload.copy()

        self.assert_incomplete_finished_match(payload)

    def test_finished_match_with_null_scores(self):
        payload = self.payload.copy()
        payload.update({
            "home_score": None,
            "away_score": None,
        })

        self.assert_incomplete_finished_match(payload)

    def test_finished_match_missing_home_score(self):
        payload = self.payload.copy()
        payload["away_score"] = 2

        self.assert_incomplete_finished_match(payload)

    def test_finished_match_missing_away_score(self):
        payload = self.payload.copy()
        payload["home_score"] = 2

        self.assert_incomplete_finished_match(payload)

    def test_finished_match_null_home_score(self):
        payload = self.payload.copy()
        payload.update({
            "home_score": None,
            "away_score": 2,
        })

        self.assert_incomplete_finished_match(payload)

    def test_finished_match_null_away_score(self):
        payload = self.payload.copy()
        payload.update({
            "home_score": 2,
            "away_score": None,
        })

        self.assert_incomplete_finished_match(payload)

    def test_finished_match_null_home_zero_away(self):
        payload = self.payload.copy()
        payload.update({
            "home_score": None,
            "away_score": 0,
        })

        self.assert_incomplete_finished_match(payload)

    def test_finished_match_zero_home_null_away(self):
        payload = self.payload.copy()
        payload.update({
            "home_score": 0,
            "away_score": None,
        })

        self.assert_incomplete_finished_match(payload)


class FixturePenaltyScoreTests(TestCase):

    def setUp(self):
        FixtureRequiredFieldTests.setUp(self)

        self.payload.update({
            "status": "FINISHED",
            "home_score": 1,
            "away_score": 1,
        })

    def assert_valid_penalties(
        self,
        payload,
        expected_home,
        expected_away,
    ):
        fixture = (
            FixtureOptionalRelationshipTests
            .assert_valid_fixture(self, payload)
        )

        self.assertEqual(
            fixture.home_penalties,
            expected_home,
        )

        self.assertEqual(
            fixture.away_penalties,
            expected_away,
        )

        self.assertEqual(fixture.home_score, 1)
        self.assertEqual(fixture.away_score, 1)
        self.assertEqual(
            fixture.status,
            Match.MatchStatus.FINISHED,
        )

        return fixture

    def assert_invalid_penalties(self, payload, field):
        FixtureRequiredFieldTests.assert_invalid_fixture(
            self,
            payload,
            field,
        )

    def test_penalties_omitted(self):
        payload = self.payload.copy()

        self.assert_valid_penalties(
            payload,
            None,
            None,
        )

    def test_penalties_explicitly_null(self):
        payload = self.payload.copy()
        payload.update({
            "home_penalties": None,
            "away_penalties": None,
        })

        self.assert_valid_penalties(
            payload,
            None,
            None,
        )

    def test_valid_home_penalty_win(self):
        payload = self.payload.copy()
        payload.update({
            "home_penalties": 5,
            "away_penalties": 4,
        })

        self.assert_valid_penalties(payload, 5, 4)

    def test_valid_away_penalty_win(self):
        payload = self.payload.copy()
        payload.update({
            "home_penalties": 3,
            "away_penalties": 4,
        })

        self.assert_valid_penalties(payload, 3, 4)

    def test_zero_home_penalties(self):
        payload = self.payload.copy()
        payload.update({
            "home_penalties": 0,
            "away_penalties": 3,
        })

        self.assert_valid_penalties(payload, 0, 3)

    def test_zero_away_penalties(self):
        payload = self.payload.copy()
        payload.update({
            "home_penalties": 3,
            "away_penalties": 0,
        })

        self.assert_valid_penalties(payload, 3, 0)

    def test_negative_home_penalties(self):
        payload = self.payload.copy()
        payload.update({
            "home_penalties": -1,
            "away_penalties": 3,
        })

        self.assert_invalid_penalties(
            payload,
            "home_penalties",
        )

    def test_negative_away_penalties(self):
        payload = self.payload.copy()
        payload.update({
            "home_penalties": 3,
            "away_penalties": -1,
        })

        self.assert_invalid_penalties(
            payload,
            "away_penalties",
        )

    def test_non_numeric_home_penalties(self):
        payload = self.payload.copy()
        payload.update({
            "home_penalties": "invalid",
            "away_penalties": 3,
        })

        self.assert_invalid_penalties(
            payload,
            "home_penalties",
        )

    def test_non_numeric_away_penalties(self):
        payload = self.payload.copy()
        payload.update({
            "home_penalties": 3,
            "away_penalties": "invalid",
        })

        self.assert_invalid_penalties(
            payload,
            "away_penalties",
        )

    def test_fractional_home_penalties(self):
        payload = self.payload.copy()
        payload.update({
            "home_penalties": 2.5,
            "away_penalties": 3,
        })

        self.assert_invalid_penalties(
            payload,
            "home_penalties",
        )

    def test_fractional_away_penalties(self):
        payload = self.payload.copy()
        payload.update({
            "home_penalties": 3,
            "away_penalties": 2.5,
        })

        self.assert_invalid_penalties(
            payload,
            "away_penalties",
        )

    def test_home_penalties_exceed_field_limit(self):
        payload = self.payload.copy()
        payload.update({
            "home_penalties": 32768,
            "away_penalties": 3,
        })

        self.assert_invalid_penalties(
            payload,
            "home_penalties",
        )

    def test_away_penalties_exceed_field_limit(self):
        payload = self.payload.copy()
        payload.update({
            "home_penalties": 3,
            "away_penalties": 32768,
        })

        self.assert_invalid_penalties(
            payload,
            "away_penalties",
        )


class FixtureResultUpdateTests(TestCase):

    def setUp(self):
        FixtureUpdateValidationTests.setUp(self)

    def fixture_snapshot(self):
        return FixtureUpdateValidationTests.fixture_snapshot(
            self,
        )

    def assert_invalid_update(
        self,
        method,
        payload,
        field,
        expected_message=None,
    ):
        FixtureUpdateValidationTests.assert_invalid_update(
            self,
            method,
            payload,
            field,
            expected_message,
        )

    def assert_valid_update(self, method, payload, expected):
        original_fixture = self.fixture_snapshot()
        original_count = Match.objects.count()

        request = getattr(self.client, method)

        response = request(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        original_fixture.update(expected)

        self.assertEqual(
            self.fixture_snapshot(),
            original_fixture,
        )

        self.assertEqual(
            Match.objects.count(),
            original_count,
        )

    def set_fixture_result(
        self,
        match_status,
        home_score=None,
        away_score=None,
    ):
        self.fixture.status = match_status
        self.fixture.home_score = home_score
        self.fixture.away_score = away_score

        self.fixture.save(
            update_fields=[
                "status",
                "home_score",
                "away_score",
            ],
        )

    def assert_invalid_finished_update(
        self,
        method,
        payload,
    ):
        self.assert_invalid_update(
            method,
            payload,
            "status",
            (
                "A finished match must have "
                "both home and away scores."
            ),
        )

    def test_patch_scheduled_to_live(self):
        self.assert_valid_update(
            "patch",
            {"status": "LIVE"},
            {"status": "LIVE"},
        )

    def test_patch_live_match_scores(self):
        self.set_fixture_result("LIVE", 0, 0)

        payload = {
            "home_score": 2,
            "away_score": 1,
        }

        self.assert_valid_update(
            "patch",
            payload,
            payload,
        )

    def test_patch_live_to_finished(self):
        self.set_fixture_result("LIVE", 1, 1)

        payload = {
            "status": "FINISHED",
            "home_score": 2,
            "away_score": 1,
        }

        self.assert_valid_update(
            "patch",
            payload,
            payload,
        )

    def test_patch_scheduled_to_finished_with_scores(self):
        payload = {
            "status": "FINISHED",
            "home_score": 3,
            "away_score": 0,
        }

        self.assert_valid_update(
            "patch",
            payload,
            payload,
        )

    def test_patch_finished_using_existing_scores(self):
        self.set_fixture_result("LIVE", 0, 0)

        self.assert_valid_update(
            "patch",
            {"status": "FINISHED"},
            {"status": "FINISHED"},
        )

    def test_patch_finished_without_scores(self):
        self.assert_invalid_finished_update(
            "patch",
            {"status": "FINISHED"},
        )

    def test_patch_finished_with_only_home_score(self):
        self.assert_invalid_finished_update(
            "patch",
            {
                "status": "FINISHED",
                "home_score": 2,
            },
        )

    def test_patch_finished_with_only_away_score(self):
        self.assert_invalid_finished_update(
            "patch",
            {
                "status": "FINISHED",
                "away_score": 2,
            },
        )

    def test_patch_correct_finished_match_scores(self):
        self.set_fixture_result("FINISHED", 2, 1)

        payload = {
            "home_score": 3,
            "away_score": 1,
        }

        self.assert_valid_update(
            "patch",
            payload,
            payload,
        )

    def test_patch_clear_finished_home_score(self):
        self.set_fixture_result("FINISHED", 2, 1)

        self.assert_invalid_finished_update(
            "patch",
            {"home_score": None},
        )

    def test_patch_clear_finished_away_score(self):
        self.set_fixture_result("FINISHED", 2, 1)

        self.assert_invalid_finished_update(
            "patch",
            {"away_score": None},
        )

    def test_patch_negative_home_score(self):
        self.assert_invalid_update(
            "patch",
            {"home_score": -1},
            "home_score",
        )

    def test_patch_negative_away_score(self):
        self.assert_invalid_update(
            "patch",
            {"away_score": -1},
            "away_score",
        )

    def test_patch_invalid_status(self):
        self.assert_invalid_update(
            "patch",
            {"status": "INVALID"},
            "status",
        )

    def test_patch_penalty_scores(self):
        self.set_fixture_result("FINISHED", 1, 1)

        payload = {
            "home_penalties": 5,
            "away_penalties": 4,
        }

        self.assert_valid_update(
            "patch",
            payload,
            payload,
        )

    def test_patch_negative_home_penalties(self):
        self.set_fixture_result("FINISHED", 1, 1)

        self.assert_invalid_update(
            "patch",
            {"home_penalties": -1},
            "home_penalties",
        )

    def test_patch_negative_away_penalties(self):
        self.set_fixture_result("FINISHED", 1, 1)

        self.assert_invalid_update(
            "patch",
            {"away_penalties": -1},
            "away_penalties",
        )

    def test_put_finished_with_valid_scores(self):
        payload = self.update_payload.copy()
        result = {
            "status": "FINISHED",
            "home_score": 2,
            "away_score": 0,
        }

        payload.update(result)

        self.assert_valid_update(
            "put",
            payload,
            result,
        )

    def test_put_finished_without_scores(self):
        payload = self.update_payload.copy()
        payload["status"] = "FINISHED"

        self.assert_invalid_finished_update(
            "put",
            payload,
        )

    def test_put_finished_with_null_scores(self):
        self.set_fixture_result("FINISHED", 2, 1)

        payload = self.update_payload.copy()
        payload.update({
            "status": "FINISHED",
            "home_score": None,
            "away_score": None,
        })

        self.assert_invalid_finished_update(
            "put",
            payload,
        )


class FixtureParticipationTests(TestCase):

    def setUp(self):
        FixtureRequiredFieldTests.setUp(self)

        self.registration_error = (
            "This club is not registered "
            "for the selected season."
        )

    def remove_registration(self, club):
        CompetitionEntry.objects.filter(
            season=self.season,
            club=club,
        ).delete()

    def register_club(self, club):
        return CompetitionEntry.objects.create(
            season=self.season,
            club=club,
        )

    def assert_valid_participation(self, payload):
        return (
            FixtureOptionalRelationshipTests
            .assert_valid_fixture(self, payload)
        )

    def assert_invalid_participation(
        self,
        payload,
        field,
    ):
        FixtureRequiredFieldTests.assert_invalid_fixture(
            self,
            payload,
            field,
            self.registration_error,
        )

    def test_both_clubs_registered(self):
        fixture = self.assert_valid_participation(
            self.payload.copy(),
        )

        self.assertEqual(
            fixture.season_id,
            self.season.pk,
        )

    def test_home_club_not_registered(self):
        self.remove_registration(self.arsenal)

        self.assert_invalid_participation(
            self.payload.copy(),
            "home_club",
        )

    def test_away_club_not_registered(self):
        self.remove_registration(self.chelsea)

        self.assert_invalid_participation(
            self.payload.copy(),
            "away_club",
        )

    def test_neither_club_registered(self):
        self.remove_registration(self.arsenal)
        self.remove_registration(self.chelsea)

        self.assert_invalid_participation(
            self.payload.copy(),
            "home_club",
        )

    def test_home_club_registered_after_rejection(self):
        self.remove_registration(self.arsenal)

        self.assert_invalid_participation(
            self.payload.copy(),
            "home_club",
        )

        self.register_club(self.arsenal)

        fixture = self.assert_valid_participation(
            self.payload.copy(),
        )

        self.assertEqual(
            fixture.season_id,
            self.season.pk,
        )

    def test_away_club_registered_after_rejection(self):
        self.remove_registration(self.chelsea)

        self.assert_invalid_participation(
            self.payload.copy(),
            "away_club",
        )

        self.register_club(self.chelsea)

        fixture = self.assert_valid_participation(
            self.payload.copy(),
        )

        self.assertEqual(
            fixture.season_id,
            self.season.pk,
        )

    def test_unregistered_clubs_without_season(self):
        self.remove_registration(self.arsenal)
        self.remove_registration(self.chelsea)

        payload = self.payload.copy()
        payload["season"] = None

        fixture = self.assert_valid_participation(
            payload,
        )

        self.assertIsNone(fixture.season_id)


class FixtureParticipationUpdateTests(TestCase):

    def setUp(self):
        FixtureUpdateValidationTests.setUp(self)

        self.registration_error = (
            "This club is not registered "
            "for the selected season."
        )

        self.manchester_city = Club.objects.create(
            name="Manchester City",
            short_name="MCI",
            league=self.league,
            city="Manchester",
            stadium_name="Etihad Stadium",
        )

        self.tottenham = Club.objects.create(
            name="Tottenham Hotspur",
            short_name="TOT",
            league=self.league,
            city="London",
            stadium_name="Tottenham Hotspur Stadium",
        )

    def fixture_snapshot(self):
        return FixtureUpdateValidationTests.fixture_snapshot(
            self,
        )

    def assert_valid_update(self, method, payload, expected):
        FixtureResultUpdateTests.assert_valid_update(
            self,
            method,
            payload,
            expected,
        )

    def assert_invalid_participation_update(
        self,
        method,
        payload,
        field,
    ):
        FixtureUpdateValidationTests.assert_invalid_update(
            self,
            method,
            payload,
            field,
            self.registration_error,
        )

    def test_patch_registered_home_club(self):
        self.assert_valid_update(
            "patch",
            {"home_club": self.chelsea.pk},
            {"home_club_id": self.chelsea.pk},
        )

    def test_patch_registered_away_club(self):
        self.assert_valid_update(
            "patch",
            {"away_club": self.chelsea.pk},
            {"away_club_id": self.chelsea.pk},
        )

    def test_patch_unregistered_home_club(self):
        self.assert_invalid_participation_update(
            "patch",
            {"home_club": self.manchester_city.pk},
            "home_club",
        )

    def test_patch_unregistered_away_club(self):
        self.assert_invalid_participation_update(
            "patch",
            {"away_club": self.manchester_city.pk},
            "away_club",
        )

    def test_patch_both_unregistered_clubs(self):
        self.assert_invalid_participation_update(
            "patch",
            {
                "home_club": self.manchester_city.pk,
                "away_club": self.tottenham.pk,
            },
            "home_club",
        )

    def test_patch_club_after_registration(self):
        payload = {
            "away_club": self.manchester_city.pk,
        }

        self.assert_invalid_participation_update(
            "patch",
            payload,
            "away_club",
        )

        CompetitionEntry.objects.create(
            season=self.season,
            club=self.manchester_city,
        )

        self.assert_valid_update(
            "patch",
            payload,
            {
                "away_club_id": self.manchester_city.pk,
            },
        )

    def test_patch_unrelated_field_valid_registrations(self):
        self.assert_valid_update(
            "patch",
            {"matchweek": 3},
            {"matchweek": 3},
        )

    def test_patch_unrelated_field_missing_home_registration(
        self,
    ):
        CompetitionEntry.objects.filter(
            season=self.season,
            club=self.liverpool,
        ).delete()

        self.assert_invalid_participation_update(
            "patch",
            {"matchweek": 3},
            "home_club",
        )

    def test_patch_unrelated_field_missing_away_registration(
        self,
    ):
        CompetitionEntry.objects.filter(
            season=self.season,
            club=self.arsenal,
        ).delete()

        self.assert_invalid_participation_update(
            "patch",
            {"matchweek": 3},
            "away_club",
        )

    def test_put_registered_clubs(self):
        payload = self.update_payload.copy()

        payload.update({
            "home_club": self.arsenal.pk,
            "away_club": self.chelsea.pk,
        })

        self.assert_valid_update(
            "put",
            payload,
            {
                "home_club_id": self.arsenal.pk,
                "away_club_id": self.chelsea.pk,
            },
        )

    def test_put_unregistered_home_club(self):
        payload = self.update_payload.copy()
        payload["home_club"] = self.manchester_city.pk

        self.assert_invalid_participation_update(
            "put",
            payload,
            "home_club",
        )

    def test_put_unregistered_away_club(self):
        payload = self.update_payload.copy()
        payload["away_club"] = self.manchester_city.pk

        self.assert_invalid_participation_update(
            "put",
            payload,
            "away_club",
        )


class FixtureCrossSeasonParticipationTests(TestCase):

    def setUp(self):
        FixtureUpdateValidationTests.setUp(self)

        self.registration_error = (
            "This club is not registered "
            "for the selected season."
        )

        self.previous_season = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 8, 15),
            end_date=date(2026, 5, 24),
            is_current=False,
        )

        self.other_competition = Competition.objects.create(
            name="UEFA Champions League",
            country="Europe",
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

    def register_clubs(self, season, *clubs):
        for club in clubs:
            CompetitionEntry.objects.create(
                season=season,
                club=club,
            )

    def remove_current_registration(self, club):
        CompetitionEntry.objects.filter(
            season=self.season,
            club=club,
        ).delete()

    def fixture_snapshot(self):
        return FixtureUpdateValidationTests.fixture_snapshot(
            self,
        )

    def assert_invalid_creation(self, payload, field):
        FixtureRequiredFieldTests.assert_invalid_fixture(
            self,
            payload,
            field,
            self.registration_error,
        )

    def assert_valid_creation(self, payload, season):
        fixture = (
            FixtureOptionalRelationshipTests
            .assert_valid_fixture(self, payload)
        )

        self.assertEqual(
            fixture.season_id,
            season.pk,
        )

    def assert_invalid_update(self, method, payload, field):
        FixtureUpdateValidationTests.assert_invalid_update(
            self,
            method,
            payload,
            field,
            self.registration_error,
        )

    def assert_valid_update(self, method, payload, expected):
        FixtureResultUpdateTests.assert_valid_update(
            self,
            method,
            payload,
            expected,
        )

    def test_home_registered_only_in_previous_season(self):
        self.remove_current_registration(self.arsenal)

        self.register_clubs(
            self.previous_season,
            self.arsenal,
        )

        self.assert_invalid_creation(
            self.payload.copy(),
            "home_club",
        )

    def test_away_registered_only_in_previous_season(self):
        self.remove_current_registration(self.chelsea)

        self.register_clubs(
            self.previous_season,
            self.chelsea,
        )

        self.assert_invalid_creation(
            self.payload.copy(),
            "away_club",
        )

    def test_create_fixture_in_previous_season(self):
        self.register_clubs(
            self.previous_season,
            self.arsenal,
            self.chelsea,
        )

        payload = self.payload.copy()
        payload["season"] = self.previous_season.pk

        self.assert_valid_creation(
            payload,
            self.previous_season,
        )

    def test_home_registered_only_in_other_competition(self):
        self.remove_current_registration(self.arsenal)

        self.register_clubs(
            self.other_season,
            self.arsenal,
        )

        self.assert_invalid_creation(
            self.payload.copy(),
            "home_club",
        )

    def test_away_registered_only_in_other_competition(self):
        self.remove_current_registration(self.chelsea)

        self.register_clubs(
            self.other_season,
            self.chelsea,
        )

        self.assert_invalid_creation(
            self.payload.copy(),
            "away_club",
        )

    def test_create_fixture_in_other_competition(self):
        self.register_clubs(
            self.other_season,
            self.arsenal,
            self.chelsea,
        )

        payload = self.payload.copy()
        payload["season"] = self.other_season.pk

        self.assert_valid_creation(
            payload,
            self.other_season,
        )

    def test_patch_season_missing_home_registration(self):
        self.register_clubs(
            self.previous_season,
            self.arsenal,
        )

        self.assert_invalid_update(
            "patch",
            {"season": self.previous_season.pk},
            "home_club",
        )

    def test_patch_season_missing_away_registration(self):
        self.register_clubs(
            self.previous_season,
            self.liverpool,
        )

        self.assert_invalid_update(
            "patch",
            {"season": self.previous_season.pk},
            "away_club",
        )

    def test_patch_season_valid_registrations(self):
        self.register_clubs(
            self.previous_season,
            self.liverpool,
            self.arsenal,
        )

        self.assert_valid_update(
            "patch",
            {"season": self.previous_season.pk},
            {"season_id": self.previous_season.pk},
        )

    def test_patch_other_competition_missing_registration(self):
        self.register_clubs(
            self.other_season,
            self.liverpool,
        )

        self.assert_invalid_update(
            "patch",
            {"season": self.other_season.pk},
            "away_club",
        )

    def test_patch_other_competition_valid_registrations(self):
        self.register_clubs(
            self.other_season,
            self.liverpool,
            self.arsenal,
        )

        self.assert_valid_update(
            "patch",
            {"season": self.other_season.pk},
            {"season_id": self.other_season.pk},
        )

    def test_put_season_missing_registration(self):
        self.register_clubs(
            self.previous_season,
            self.liverpool,
        )

        payload = self.update_payload.copy()
        payload["season"] = self.previous_season.pk

        self.assert_invalid_update(
            "put",
            payload,
            "away_club",
        )

    def test_put_season_valid_registrations(self):
        self.register_clubs(
            self.previous_season,
            self.liverpool,
            self.arsenal,
        )

        payload = self.update_payload.copy()
        payload["season"] = self.previous_season.pk

        self.assert_valid_update(
            "put",
            payload,
            {"season_id": self.previous_season.pk},
        )

    def test_put_other_competition_valid_registrations(self):
        self.register_clubs(
            self.other_season,
            self.liverpool,
            self.arsenal,
        )

        payload = self.update_payload.copy()
        payload["season"] = self.other_season.pk

        self.assert_valid_update(
            "put",
            payload,
            {"season_id": self.other_season.pk},
        )


class FixtureGroupParticipationAPITests(TestCase):

    def setUp(self):
        from competitions.models import CompetitionGroup

        FixtureUpdateValidationTests.setUp(self)

        self.group_error = (
            "Both clubs must belong to the same "
            "group for a group-stage fixture."
        )

        self.group_a = CompetitionGroup.objects.create(
            season=self.season,
            name="Group A",
        )

        self.group_b = CompetitionGroup.objects.create(
            season=self.season,
            name="Group B",
        )

        CompetitionEntry.objects.filter(
            season=self.season,
            club__in=[self.liverpool, self.arsenal],
        ).update(group=self.group_a)

        CompetitionEntry.objects.filter(
            season=self.season,
            club=self.chelsea,
        ).update(group=self.group_b)

        self.manchester_city = Club.objects.create(
            name="Manchester City",
            short_name="MCI",
            league=self.league,
            city="Manchester",
            stadium_name="Etihad Stadium",
        )

        CompetitionEntry.objects.create(
            season=self.season,
            club=self.manchester_city,
            group=self.group_a,
        )

        self.tottenham = Club.objects.create(
            name="Tottenham Hotspur",
            short_name="TOT",
            league=self.league,
            city="London",
            stadium_name="Tottenham Hotspur Stadium",
        )

        CompetitionEntry.objects.create(
            season=self.season,
            club=self.tottenham,
        )

    def fixture_snapshot(self):
        return FixtureUpdateValidationTests.fixture_snapshot(
            self,
        )

    def assert_invalid_creation(self, payload):
        FixtureRequiredFieldTests.assert_invalid_fixture(
            self,
            payload,
            "away_club",
            self.group_error,
        )

    def assert_invalid_update(self, method, payload):
        FixtureUpdateValidationTests.assert_invalid_update(
            self,
            method,
            payload,
            "away_club",
            self.group_error,
        )

    def assert_valid_update(self, method, payload, expected):
        FixtureResultUpdateTests.assert_valid_update(
            self,
            method,
            payload,
            expected,
        )

    def create_previous_grouped_season(self, same_group):
        from competitions.models import CompetitionGroup

        previous_season = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 8, 15),
            end_date=date(2026, 5, 24),
            is_current=False,
        )

        group_a = CompetitionGroup.objects.create(
            season=previous_season,
            name="Group A",
        )

        group_b = CompetitionGroup.objects.create(
            season=previous_season,
            name="Group B",
        )

        CompetitionEntry.objects.create(
            season=previous_season,
            club=self.liverpool,
            group=group_a,
        )

        CompetitionEntry.objects.create(
            season=previous_season,
            club=self.arsenal,
            group=group_a if same_group else group_b,
        )

        return previous_season

    def test_post_same_group_fixture(self):
        payload = self.payload.copy()

        payload.update({
            "home_club": self.arsenal.pk,
            "away_club": self.manchester_city.pk,
        })

        original_count = Match.objects.count()

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            Match.objects.count(),
            original_count + 1,
        )

        fixture = Match.objects.get(
            pk=response.data["id"],
        )

        self.assertEqual(
            fixture.home_club_id,
            self.arsenal.pk,
        )

        self.assertEqual(
            fixture.away_club_id,
            self.manchester_city.pk,
        )

        self.assertEqual(
            fixture.season_id,
            self.season.pk,
        )

    def test_post_cross_group_fixture(self):
        self.assert_invalid_creation(
            self.payload.copy(),
        )

    def test_post_unassigned_home_club(self):
        payload = self.payload.copy()

        payload.update({
            "home_club": self.tottenham.pk,
            "away_club": self.arsenal.pk,
        })

        self.assert_invalid_creation(payload)

    def test_patch_home_club_to_different_group(self):
        self.assert_invalid_update(
            "patch",
            {"home_club": self.chelsea.pk},
        )

    def test_patch_away_club_to_different_group(self):
        self.assert_invalid_update(
            "patch",
            {"away_club": self.chelsea.pk},
        )

    def test_patch_unassigned_home_club(self):
        self.assert_invalid_update(
            "patch",
            {"home_club": self.tottenham.pk},
        )

    def test_patch_unassigned_away_club(self):
        self.assert_invalid_update(
            "patch",
            {"away_club": self.tottenham.pk},
        )

    def test_put_cross_group_fixture(self):
        payload = self.update_payload.copy()
        payload["away_club"] = self.chelsea.pk

        self.assert_invalid_update(
            "put",
            payload,
        )

    def test_put_same_group_fixture(self):
        payload = self.update_payload.copy()
        payload["away_club"] = self.manchester_city.pk

        self.assert_valid_update(
            "put",
            payload,
            {
                "away_club_id": self.manchester_city.pk,
            },
        )

    def test_patch_season_incompatible_groups(self):
        previous_season = (
            self.create_previous_grouped_season(
                same_group=False,
            )
        )

        self.assert_invalid_update(
            "patch",
            {"season": previous_season.pk},
        )

    def test_patch_season_compatible_groups(self):
        previous_season = (
            self.create_previous_grouped_season(
                same_group=True,
            )
        )

        self.assert_valid_update(
            "patch",
            {"season": previous_season.pk},
            {"season_id": previous_season.pk},
        )

    def test_patch_same_group_match_result(self):
        payload = {
            "status": "FINISHED",
            "home_score": 2,
            "away_score": 1,
        }

        self.assert_valid_update(
            "patch",
            payload,
            payload,
        )


class FixtureFilteringTests(TestCase):

    def setUp(self):
        FixtureAPITests.setUp(self)

        self.other_league = League.objects.create(
            name="La Liga",
            country="Spain",
            code="LALIGA",
        )

        self.real_madrid = Club.objects.create(
            name="Real Madrid",
            short_name="RMA",
            league=self.other_league,
            city="Madrid",
            stadium_name="Santiago Bernabeu",
        )

        self.barcelona = Club.objects.create(
            name="Barcelona",
            short_name="BAR",
            league=self.other_league,
            city="Barcelona",
            stadium_name="Camp Nou",
        )

        self.unused_club = Club.objects.create(
            name="Everton",
            short_name="EVE",
            league=self.league,
            city="Liverpool",
            stadium_name="Hill Dickinson Stadium",
        )

        self.previous_season = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 8, 15),
            end_date=date(2026, 5, 24),
            is_current=False,
        )

        self.other_competition = Competition.objects.create(
            name="UEFA Champions League",
            country="Europe",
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

        for club in (self.liverpool, self.arsenal):
            CompetitionEntry.objects.create(
                season=self.previous_season,
                club=club,
            )

        for club in (
            self.liverpool,
            self.real_madrid,
            self.barcelona,
        ):
            CompetitionEntry.objects.create(
                season=self.other_season,
                club=club,
            )

        self.live_fixture = Match.objects.create(
            league=self.league,
            season=self.season,
            home_club=self.chelsea,
            away_club=self.liverpool,
            kickoff=self.kickoff + timedelta(days=1),
            status="LIVE",
            matchweek=2,
            home_score=1,
            away_score=0,
        )

        self.finished_fixture = Match.objects.create(
            league=self.league,
            season=self.previous_season,
            home_club=self.arsenal,
            away_club=self.liverpool,
            kickoff=self.kickoff - timedelta(days=365),
            status="FINISHED",
            matchweek=1,
            home_score=2,
            away_score=1,
        )

        self.postponed_fixture = Match.objects.create(
            league=self.league,
            season=self.season,
            home_club=self.arsenal,
            away_club=self.chelsea,
            kickoff=self.kickoff + timedelta(days=2),
            status="POSTPONED",
            matchweek=2,
        )

        self.cancelled_fixture = Match.objects.create(
            league=self.other_league,
            home_club=self.real_madrid,
            away_club=self.barcelona,
            kickoff=self.kickoff + timedelta(days=3),
            status="CANCELLED",
            matchweek=1,
        )

        self.champions_league_fixture = Match.objects.create(
            season=self.other_season,
            home_club=self.real_madrid,
            away_club=self.liverpool,
            kickoff=self.kickoff + timedelta(days=4),
            status="SCHEDULED",
            matchweek=1,
        )

        self.all_fixtures = [
            self.fixture,
            self.live_fixture,
            self.finished_fixture,
            self.postponed_fixture,
            self.cancelled_fixture,
            self.champions_league_fixture,
        ]

    def assert_filtered_fixtures(self, params, expected):
        original_count = Match.objects.count()

        response = self.client.get(
            self.list_url,
            params,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        actual_ids = [
            item["id"]
            for item in response.data
        ]

        expected_ids = [
            fixture.pk
            for fixture in expected
        ]

        self.assertCountEqual(
            actual_ids,
            expected_ids,
        )

        self.assertEqual(
            Match.objects.count(),
            original_count,
        )

    def test_no_filters_returns_all_fixtures(self):
        self.assert_filtered_fixtures(
            {},
            self.all_fixtures,
        )

    def test_filter_by_league(self):
        self.assert_filtered_fixtures(
            {"league": self.league.pk},
            [
                self.fixture,
                self.live_fixture,
                self.finished_fixture,
                self.postponed_fixture,
            ],
        )

    def test_filter_by_other_league(self):
        self.assert_filtered_fixtures(
            {"league": self.other_league.pk},
            [self.cancelled_fixture],
        )

    def test_filter_by_liverpool_home_and_away(self):
        self.assert_filtered_fixtures(
            {"club": self.liverpool.pk},
            [
                self.fixture,
                self.live_fixture,
                self.finished_fixture,
                self.champions_league_fixture,
            ],
        )

    def test_filter_by_arsenal_home_and_away(self):
        self.assert_filtered_fixtures(
            {"club": self.arsenal.pk},
            [
                self.fixture,
                self.finished_fixture,
                self.postponed_fixture,
            ],
        )

    def test_filter_by_club_without_fixtures(self):
        self.assert_filtered_fixtures(
            {"club": self.unused_club.pk},
            [],
        )

    def test_filter_by_scheduled_status(self):
        self.assert_filtered_fixtures(
            {"status": "SCHEDULED"},
            [
                self.fixture,
                self.champions_league_fixture,
            ],
        )

    def test_filter_by_live_status(self):
        self.assert_filtered_fixtures(
            {"status": "LIVE"},
            [self.live_fixture],
        )

    def test_filter_by_finished_status(self):
        self.assert_filtered_fixtures(
            {"status": "FINISHED"},
            [self.finished_fixture],
        )

    def test_filter_by_postponed_status(self):
        self.assert_filtered_fixtures(
            {"status": "POSTPONED"},
            [self.postponed_fixture],
        )

    def test_filter_by_cancelled_status(self):
        self.assert_filtered_fixtures(
            {"status": "CANCELLED"},
            [self.cancelled_fixture],
        )

    def test_filter_by_lowercase_status(self):
        self.assert_filtered_fixtures(
            {"status": "finished"},
            [self.finished_fixture],
        )

    def test_filter_by_mixed_case_status(self):
        self.assert_filtered_fixtures(
            {"status": "FiNiShEd"},
            [self.finished_fixture],
        )

    def test_filter_by_matchweek_one(self):
        self.assert_filtered_fixtures(
            {"matchweek": 1},
            [
                self.fixture,
                self.finished_fixture,
                self.cancelled_fixture,
                self.champions_league_fixture,
            ],
        )

    def test_filter_by_matchweek_two(self):
        self.assert_filtered_fixtures(
            {"matchweek": 2},
            [
                self.live_fixture,
                self.postponed_fixture,
            ],
        )

    def test_filter_by_current_season(self):
        self.assert_filtered_fixtures(
            {"season": self.season.pk},
            [
                self.fixture,
                self.live_fixture,
                self.postponed_fixture,
            ],
        )

    def test_filter_by_previous_season(self):
        self.assert_filtered_fixtures(
            {"season": self.previous_season.pk},
            [self.finished_fixture],
        )

    def test_filter_by_other_competition_season(self):
        self.assert_filtered_fixtures(
            {"season": self.other_season.pk},
            [self.champions_league_fixture],
        )

    def test_filter_by_competition(self):
        self.assert_filtered_fixtures(
            {"competition": self.competition.pk},
            [
                self.fixture,
                self.live_fixture,
                self.finished_fixture,
                self.postponed_fixture,
            ],
        )

    def test_filter_by_other_competition(self):
        self.assert_filtered_fixtures(
            {"competition": self.other_competition.pk},
            [self.champions_league_fixture],
        )


class FixtureCombinedFilteringTests(TestCase):

    def setUp(self):
        FixtureFilteringTests.setUp(self)

    def assert_filtered_fixtures(self, params, expected):
        FixtureFilteringTests.assert_filtered_fixtures(
            self,
            params,
            expected,
        )

    def test_filter_by_league_and_club(self):
        self.assert_filtered_fixtures(
            {
                "league": self.league.pk,
                "club": self.liverpool.pk,
            },
            [
                self.fixture,
                self.live_fixture,
                self.finished_fixture,
            ],
        )

    def test_filter_by_league_and_status(self):
        self.assert_filtered_fixtures(
            {
                "league": self.league.pk,
                "status": "SCHEDULED",
            },
            [self.fixture],
        )

    def test_filter_by_club_and_status(self):
        self.assert_filtered_fixtures(
            {
                "club": self.liverpool.pk,
                "status": "SCHEDULED",
            },
            [
                self.fixture,
                self.champions_league_fixture,
            ],
        )

    def test_filter_by_club_and_current_season(self):
        self.assert_filtered_fixtures(
            {
                "club": self.liverpool.pk,
                "season": self.season.pk,
            },
            [
                self.fixture,
                self.live_fixture,
            ],
        )

    def test_filter_by_club_and_previous_season(self):
        self.assert_filtered_fixtures(
            {
                "club": self.liverpool.pk,
                "season": self.previous_season.pk,
            },
            [self.finished_fixture],
        )

    def test_filter_by_club_and_competition(self):
        self.assert_filtered_fixtures(
            {
                "club": self.liverpool.pk,
                "competition": self.competition.pk,
            },
            [
                self.fixture,
                self.live_fixture,
                self.finished_fixture,
            ],
        )

    def test_filter_by_club_and_other_competition(self):
        self.assert_filtered_fixtures(
            {
                "club": self.liverpool.pk,
                "competition": self.other_competition.pk,
            },
            [self.champions_league_fixture],
        )

    def test_filter_by_season_and_matchweek(self):
        self.assert_filtered_fixtures(
            {
                "season": self.season.pk,
                "matchweek": 2,
            },
            [
                self.live_fixture,
                self.postponed_fixture,
            ],
        )

    def test_filter_by_season_and_status(self):
        self.assert_filtered_fixtures(
            {
                "season": self.season.pk,
                "status": "LIVE",
            },
            [self.live_fixture],
        )

    def test_filter_by_competition_and_matchweek(self):
        self.assert_filtered_fixtures(
            {
                "competition": self.competition.pk,
                "matchweek": 1,
            },
            [
                self.fixture,
                self.finished_fixture,
            ],
        )

    def test_filter_by_competition_and_season(self):
        self.assert_filtered_fixtures(
            {
                "competition": self.competition.pk,
                "season": self.season.pk,
            },
            [
                self.fixture,
                self.live_fixture,
                self.postponed_fixture,
            ],
        )

    def test_combine_all_six_filters(self):
        self.assert_filtered_fixtures(
            {
                "league": self.league.pk,
                "club": self.liverpool.pk,
                "status": "live",
                "matchweek": 2,
                "season": self.season.pk,
                "competition": self.competition.pk,
            },
            [self.live_fixture],
        )

    def test_conflicting_league_and_competition(self):
        self.assert_filtered_fixtures(
            {
                "league": self.other_league.pk,
                "competition": self.competition.pk,
            },
            [],
        )

    def test_conflicting_season_and_competition(self):
        self.assert_filtered_fixtures(
            {
                "season": self.previous_season.pk,
                "competition": self.other_competition.pk,
            },
            [],
        )

    def test_conflicting_club_and_status(self):
        self.assert_filtered_fixtures(
            {
                "club": self.liverpool.pk,
                "status": "CANCELLED",
            },
            [],
        )

    def test_conflicting_season_and_matchweek(self):
        self.assert_filtered_fixtures(
            {
                "season": self.previous_season.pk,
                "matchweek": 2,
            },
            [],
        )

    def test_empty_filters_return_all_fixtures(self):
        self.assert_filtered_fixtures(
            {
                "league": "",
                "club": "",
                "status": "",
                "matchweek": "",
                "season": "",
                "competition": "",
            },
            self.all_fixtures,
        )

    def test_empty_filter_with_valid_filters(self):
        self.assert_filtered_fixtures(
            {
                "league": "",
                "club": self.liverpool.pk,
                "season": self.season.pk,
                "status": "",
            },
            [
                self.fixture,
                self.live_fixture,
            ],
        )


class FixtureFilterValidationTests(TestCase):

    def setUp(self):
        FixtureFilteringTests.setUp(self)

        self.client = staff_api_client(
            user=self.staff_user,
            raise_request_exception=False,
        )

    def assert_filtered_fixtures(self, params, expected):
        FixtureFilteringTests.assert_filtered_fixtures(
            self,
            params,
            expected,
        )

    def assert_invalid_filter(self, params, field):
        original_fixtures = list(
            Match.objects.order_by("pk").values()
        )

        response = self.client.get(
            self.list_url,
            params,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            f"Invalid filter: {params}",
        )

        self.assertIn(
            field,
            response.data,
        )

        self.assertEqual(
            list(Match.objects.order_by("pk").values()),
            original_fixtures,
        )

    def test_reject_non_numeric_league(self):
        self.assert_invalid_filter(
            {"league": "abc"},
            "league",
        )

    def test_reject_non_numeric_club(self):
        self.assert_invalid_filter(
            {"club": "abc"},
            "club",
        )

    def test_reject_non_numeric_season(self):
        self.assert_invalid_filter(
            {"season": "abc"},
            "season",
        )

    def test_reject_non_numeric_competition(self):
        self.assert_invalid_filter(
            {"competition": "abc"},
            "competition",
        )

    def test_reject_negative_league(self):
        self.assert_invalid_filter(
            {"league": -1},
            "league",
        )

    def test_reject_negative_club(self):
        self.assert_invalid_filter(
            {"club": -1},
            "club",
        )

    def test_reject_negative_season(self):
        self.assert_invalid_filter(
            {"season": -1},
            "season",
        )

    def test_reject_negative_competition(self):
        self.assert_invalid_filter(
            {"competition": -1},
            "competition",
        )

    def test_reject_zero_league(self):
        self.assert_invalid_filter(
            {"league": 0},
            "league",
        )

    def test_reject_zero_club(self):
        self.assert_invalid_filter(
            {"club": 0},
            "club",
        )

    def test_reject_zero_season(self):
        self.assert_invalid_filter(
            {"season": 0},
            "season",
        )

    def test_reject_zero_competition(self):
        self.assert_invalid_filter(
            {"competition": 0},
            "competition",
        )

    def test_reject_fractional_league(self):
        self.assert_invalid_filter(
            {"league": "1.5"},
            "league",
        )

    def test_reject_fractional_club(self):
        self.assert_invalid_filter(
            {"club": "1.5"},
            "club",
        )

    def test_reject_fractional_season(self):
        self.assert_invalid_filter(
            {"season": "1.5"},
            "season",
        )

    def test_reject_fractional_competition(self):
        self.assert_invalid_filter(
            {"competition": "1.5"},
            "competition",
        )

    def test_reject_non_numeric_matchweek(self):
        self.assert_invalid_filter(
            {"matchweek": "abc"},
            "matchweek",
        )

    def test_reject_negative_matchweek(self):
        self.assert_invalid_filter(
            {"matchweek": -1},
            "matchweek",
        )

    def test_reject_fractional_matchweek(self):
        self.assert_invalid_filter(
            {"matchweek": "1.5"},
            "matchweek",
        )

    def test_allow_zero_matchweek(self):
        self.fixture.matchweek = 0

        self.fixture.save(
            update_fields=["matchweek"],
        )

        self.assert_filtered_fixtures(
            {"matchweek": 0},
            [self.fixture],
        )

    def test_reject_unsupported_status(self):
        self.assert_invalid_filter(
            {"status": "UNKNOWN"},
            "status",
        )

    def test_reject_numeric_status(self):
        self.assert_invalid_filter(
            {"status": "123"},
            "status",
        )

    def test_filter_nonexistent_league(self):
        self.assert_filtered_fixtures(
            {"league": 999999},
            [],
        )

    def test_filter_nonexistent_club(self):
        self.assert_filtered_fixtures(
            {"club": 999999},
            [],
        )

    def test_filter_nonexistent_season(self):
        self.assert_filtered_fixtures(
            {"season": 999999},
            [],
        )

    def test_filter_nonexistent_competition(self):
        self.assert_filtered_fixtures(
            {"competition": 999999},
            [],
        )

    def test_filter_nonexistent_matchweek(self):
        self.assert_filtered_fixtures(
            {"matchweek": 999},
            [],
        )

    def test_reject_invalid_club_with_valid_season(self):
        self.assert_invalid_filter(
            {
                "club": "abc",
                "season": self.season.pk,
            },
            "club",
        )

    def test_reject_invalid_status_with_valid_club(self):
        self.assert_invalid_filter(
            {
                "club": self.liverpool.pk,
                "status": "INVALID",
            },
            "status",
        )


class FixtureOrderingAndDetailTests(TestCase):

    def setUp(self):
        FixtureFilteringTests.setUp(self)

    def assert_ordered_fixtures(self, params, expected):
        response = self.client.get(
            self.list_url,
            params,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            [item["id"] for item in response.data],
            [fixture.pk for fixture in expected],
        )

    def assert_detail_response(self, params, expected_status):
        response = self.client.get(
            self.detail_url,
            params,
        )

        self.assertEqual(
            response.status_code,
            expected_status,
            response.data,
        )

        if expected_status == status.HTTP_200_OK:
            self.assertEqual(
                response.data["id"],
                self.fixture.pk,
            )

        return response

    def assert_rejected_mutation(
        self,
        method,
        query,
        expected_status,
        payload=None,
        error_field=None,
    ):
        original_fixtures = list(
            Match.objects.order_by("pk").values()
        )

        url = f"{self.detail_url}?{query}"
        request = getattr(self.client, method)

        if method == "delete":
            response = request(url)
        else:
            response = request(
                url,
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            expected_status,
            response.data,
        )

        if error_field is not None:
            self.assertIn(
                error_field,
                response.data,
            )

        self.assertEqual(
            list(Match.objects.order_by("pk").values()),
            original_fixtures,
        )

    def test_default_ordering_by_descending_kickoff(self):
        self.assert_ordered_fixtures(
            {},
            [
                self.champions_league_fixture,
                self.cancelled_fixture,
                self.postponed_fixture,
                self.live_fixture,
                self.fixture,
                self.finished_fixture,
            ],
        )

    def test_filtered_fixtures_preserve_ordering(self):
        self.assert_ordered_fixtures(
            {"league": self.league.pk},
            [
                self.postponed_fixture,
                self.live_fixture,
                self.fixture,
                self.finished_fixture,
            ],
        )

    def test_combined_filters_preserve_ordering(self):
        self.assert_ordered_fixtures(
            {
                "club": self.liverpool.pk,
                "competition": self.competition.pk,
            },
            [
                self.live_fixture,
                self.fixture,
                self.finished_fixture,
            ],
        )

    def test_detail_without_filters(self):
        self.assert_detail_response(
            {},
            status.HTTP_200_OK,
        )

    def test_detail_with_matching_club(self):
        self.assert_detail_response(
            {"club": self.liverpool.pk},
            status.HTTP_200_OK,
        )

    def test_detail_with_matching_season(self):
        self.assert_detail_response(
            {"season": self.season.pk},
            status.HTTP_200_OK,
        )

    def test_detail_with_matching_combined_filters(self):
        self.assert_detail_response(
            {
                "league": self.league.pk,
                "club": self.liverpool.pk,
                "season": self.season.pk,
                "competition": self.competition.pk,
                "status": "scheduled",
                "matchweek": 1,
            },
            status.HTTP_200_OK,
        )

    def test_detail_with_conflicting_club(self):
        self.assert_detail_response(
            {"club": self.chelsea.pk},
            status.HTTP_404_NOT_FOUND,
        )

    def test_detail_with_conflicting_season(self):
        self.assert_detail_response(
            {"season": self.previous_season.pk},
            status.HTTP_404_NOT_FOUND,
        )

    def test_detail_with_conflicting_status(self):
        self.assert_detail_response(
            {"status": "FINISHED"},
            status.HTTP_404_NOT_FOUND,
        )

    def test_detail_with_invalid_numeric_filter(self):
        response = self.assert_detail_response(
            {"club": "abc"},
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("club", response.data)

    def test_detail_with_invalid_status_filter(self):
        response = self.assert_detail_response(
            {"status": "INVALID"},
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("status", response.data)

    def test_patch_with_conflicting_filter(self):
        self.assert_rejected_mutation(
            "patch",
            f"club={self.chelsea.pk}",
            status.HTTP_404_NOT_FOUND,
            payload={"matchweek": 3},
        )

    def test_put_with_conflicting_filter(self):
        self.assert_rejected_mutation(
            "put",
            f"season={self.previous_season.pk}",
            status.HTTP_404_NOT_FOUND,
            payload={
                "league": self.league.pk,
                "season": self.season.pk,
                "home_club": self.liverpool.pk,
                "away_club": self.arsenal.pk,
                "kickoff": self.kickoff.isoformat(),
                "status": "SCHEDULED",
                "matchweek": 3,
            },
        )

    def test_delete_with_conflicting_filter(self):
        self.assert_rejected_mutation(
            "delete",
            "status=FINISHED",
            status.HTTP_404_NOT_FOUND,
        )

    def test_patch_with_invalid_filter(self):
        self.assert_rejected_mutation(
            "patch",
            "club=abc",
            status.HTTP_400_BAD_REQUEST,
            payload={"matchweek": 3},
            error_field="club",
        )

    def test_delete_with_invalid_filter(self):
        self.assert_rejected_mutation(
            "delete",
            "matchweek=-1",
            status.HTTP_400_BAD_REQUEST,
            error_field="matchweek",
        )


class KnockoutFixtureCreationTests(TestCase):

    def setUp(self):
        from competitions.tests import (
            KnockoutAPIProtectionTests,
            KnockoutTestBase,
        )

        KnockoutTestBase.setUp(self)

        self.staff_user = create_staff_user()
        self.client = staff_api_client(user=self.staff_user)
        self.list_url = reverse("fixture-list")

        for club in (self.barcelona, self.real_madrid):
            CompetitionEntry.objects.get_or_create(
                season=self.season,
                club=club,
            )

        self.payload = {
            "league": None,
            "home_club": self.barcelona.pk,
            "away_club": self.real_madrid.pk,
            "season": self.season.pk,
            "knockout_tie": self.tie.pk,
            "kickoff": "2027-02-17T20:00:00Z",
            "status": "SCHEDULED",
            "leg": 1,
        }

    def knockout_snapshot(self):
        from competitions.models import KnockoutTie

        return list(
            KnockoutTie.objects.order_by("pk").values()
        )

    def fixture_snapshot(self):
        return list(
            Match.objects.order_by("pk").values()
        )

    def enable_two_legged_format(self):
        self.round.tie_format = "TWO_LEGGED"
        self.round.save(update_fields=["tie_format"])

    def second_leg_payload(self):
        return {
            **self.payload,
            "home_club": self.real_madrid.pk,
            "away_club": self.barcelona.pk,
            "leg": 2,
            "kickoff": "2027-03-10T20:00:00Z",
        }

    def assert_valid_creation(self, payload):
        original_count = Match.objects.count()
        original_ties = self.knockout_snapshot()

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            Match.objects.count(),
            original_count + 1,
        )

        fixture = Match.objects.get(
            pk=response.data["id"]
        )

        self.assertEqual(
            fixture.knockout_tie_id,
            self.tie.pk,
        )

        self.assertEqual(
            fixture.season_id,
            self.season.pk,
        )

        self.assertEqual(
            fixture.home_club_id,
            payload["home_club"],
        )

        self.assertEqual(
            fixture.away_club_id,
            payload["away_club"],
        )

        self.assertEqual(
            fixture.leg,
            payload["leg"],
        )

        self.assertEqual(
            fixture.status,
            "SCHEDULED",
        )

        self.assertIsNone(fixture.home_score)
        self.assertIsNone(fixture.away_score)
        self.assertIsNone(fixture.league_id)

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

        self.tie.refresh_from_db()

        self.assertFalse(self.tie.is_completed)
        self.assertIsNone(self.tie.winner_id)

        return fixture

    def assert_invalid_creation(self, payload, field):
        original_fixtures = self.fixture_snapshot()
        original_ties = self.knockout_snapshot()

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
            self.fixture_snapshot(),
            original_fixtures,
        )

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

    def test_create_scheduled_single_leg_fixture(self):
        self.assert_valid_creation(self.payload)

    def test_create_scheduled_first_leg(self):
        self.enable_two_legged_format()

        self.assert_valid_creation(self.payload)

    def test_create_scheduled_second_leg(self):
        self.enable_two_legged_format()

        self.assert_valid_creation(
            self.second_leg_payload()
        )

    def test_create_both_scheduled_legs(self):
        self.enable_two_legged_format()

        first_leg = self.assert_valid_creation(
            self.payload
        )

        second_leg = self.assert_valid_creation(
            self.second_leg_payload()
        )

        self.assertNotEqual(
            first_leg.pk,
            second_leg.pk,
        )

        self.assertEqual(
            Match.objects.filter(
                knockout_tie=self.tie
            ).count(),
            2,
        )

        self.assertEqual(
            set(
                Match.objects.filter(
                    knockout_tie=self.tie
                ).values_list("leg", flat=True)
            ),
            {1, 2},
        )

    def test_reject_missing_season(self):
        payload = self.payload.copy()
        payload.pop("season")

        self.assert_invalid_creation(
            payload,
            "season",
        )

    def test_reject_null_season(self):
        self.assert_invalid_creation(
            {
                **self.payload,
                "season": None,
            },
            "season",
        )

    def test_reject_incorrect_season(self):
        previous_season = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 7, 1),
            end_date=date(2026, 6, 30),
        )

        for club in (self.barcelona, self.real_madrid):
            CompetitionEntry.objects.create(
                season=previous_season,
                club=club,
            )

        self.assert_invalid_creation(
            {
                **self.payload,
                "season": previous_season.pk,
            },
            "season",
        )

    def test_reject_nonexistent_knockout_tie(self):
        self.assert_invalid_creation(
            {
                **self.payload,
                "knockout_tie": 999999,
            },
            "knockout_tie",
        )

    def test_reject_unregistered_home_club(self):
        CompetitionEntry.objects.filter(
            season=self.season,
            club=self.barcelona,
        ).delete()

        self.assert_invalid_creation(
            self.payload,
            "home_club",
        )

    def test_reject_unregistered_away_club(self):
        CompetitionEntry.objects.filter(
            season=self.season,
            club=self.real_madrid,
        ).delete()

        self.assert_invalid_creation(
            self.payload,
            "away_club",
        )

    def test_create_knockout_fixture_without_league(self):
        payload = self.payload.copy()
        payload.pop("league")

        self.assert_valid_creation(payload)


class KnockoutFixtureLegValidationTests(TestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

        self.atletico = Club.objects.create(
            name="Atletico Madrid",
            short_name="ATM",
            league=self.league,
            city="Madrid",
            stadium_name="Metropolitano",
        )

        CompetitionEntry.objects.create(
            season=self.season,
            club=self.atletico,
        )

    def knockout_snapshot(self):
        return KnockoutFixtureCreationTests.knockout_snapshot(
            self
        )

    def fixture_snapshot(self):
        return KnockoutFixtureCreationTests.fixture_snapshot(
            self
        )

    def enable_two_legged_format(self):
        KnockoutFixtureCreationTests.enable_two_legged_format(
            self
        )

    def second_leg_payload(self):
        return KnockoutFixtureCreationTests.second_leg_payload(
            self
        )

    def assert_invalid_creation(self, payload, field):
        KnockoutFixtureCreationTests.assert_invalid_creation(
            self,
            payload,
            field,
        )

    def assert_valid_creation(self, payload):
        return KnockoutFixtureCreationTests.assert_valid_creation(
            self,
            payload,
        )

    def test_reject_omitted_leg(self):
        payload = self.payload.copy()
        payload.pop("leg")

        self.assert_invalid_creation(payload, "leg")

    def test_reject_null_leg(self):
        self.assert_invalid_creation(
            {**self.payload, "leg": None},
            "leg",
        )

    def test_reject_zero_leg(self):
        self.assert_invalid_creation(
            {**self.payload, "leg": 0},
            "leg",
        )

    def test_reject_negative_leg(self):
        self.assert_invalid_creation(
            {**self.payload, "leg": -1},
            "leg",
        )

    def test_reject_third_leg(self):
        self.assert_invalid_creation(
            {**self.payload, "leg": 3},
            "leg",
        )

    def test_reject_non_numeric_leg(self):
        self.assert_invalid_creation(
            {**self.payload, "leg": "abc"},
            "leg",
        )

    def test_reject_fractional_leg(self):
        self.assert_invalid_creation(
            {**self.payload, "leg": 1.5},
            "leg",
        )

    def test_reject_second_leg_for_single_leg_tie(self):
        self.assert_invalid_creation(
            self.second_leg_payload(),
            "leg",
        )

    def test_reject_reversed_first_leg_clubs(self):
        self.assert_invalid_creation(
            {
                **self.payload,
                "home_club": self.real_madrid.pk,
                "away_club": self.barcelona.pk,
            },
            "knockout_tie",
        )

    def test_reject_incorrect_second_leg_club_order(self):
        self.enable_two_legged_format()

        self.assert_invalid_creation(
            {
                **self.payload,
                "leg": 2,
            },
            "knockout_tie",
        )

    def test_reject_incorrect_registered_home_club(self):
        self.assert_invalid_creation(
            {
                **self.payload,
                "home_club": self.atletico.pk,
            },
            "knockout_tie",
        )

    def test_reject_incorrect_registered_away_club(self):
        self.assert_invalid_creation(
            {
                **self.payload,
                "away_club": self.atletico.pk,
            },
            "knockout_tie",
        )

    def test_reject_leg_without_knockout_tie(self):
        payload = self.payload.copy()
        payload.pop("knockout_tie")

        self.assert_invalid_creation(
            payload,
            "leg",
        )

    def test_reject_leg_with_null_knockout_tie(self):
        self.assert_invalid_creation(
            {
                **self.payload,
                "knockout_tie": None,
            },
            "leg",
        )

    def test_reject_duplicate_second_leg(self):
        self.enable_two_legged_format()

        payload = self.second_leg_payload()

        self.assert_valid_creation(payload)

        self.assert_invalid_creation(
            payload,
            "leg",
        )

        self.assertEqual(
            Match.objects.filter(
                knockout_tie=self.tie,
                leg=2,
            ).count(),
            1,
        )


class KnockoutFixtureUpdateTests(TestCase):

    def setUp(self):
        from competitions.models import KnockoutTie

        KnockoutFixtureLegValidationTests.setUp(self)

        self.fixture = Match.objects.create(
            league=None,
            season=self.season,
            knockout_tie=self.tie,
            home_club=self.barcelona,
            away_club=self.real_madrid,
            kickoff=timezone.now() + timedelta(days=7),
            status="SCHEDULED",
            leg=1,
        )

        self.detail_url = reverse(
            "fixture-detail",
            args=[self.fixture.pk],
        )

        self.update_payload = {
            **self.payload,
            "kickoff": self.fixture.kickoff.isoformat(),
        }

        self.previous_season = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 7, 1),
            end_date=date(2026, 6, 30),
        )

        for club in (self.barcelona, self.real_madrid):
            CompetitionEntry.objects.create(
                season=self.previous_season,
                club=club,
            )

        self.another_tie = KnockoutTie.objects.create(
            knockout_round=self.round,
            home_club=self.real_madrid,
            away_club=self.barcelona,
        )

    def knockout_snapshot(self):
        return KnockoutFixtureCreationTests.knockout_snapshot(
            self
        )

    def fixture_snapshot(self):
        return KnockoutFixtureCreationTests.fixture_snapshot(
            self
        )

    def enable_two_legged_format(self):
        KnockoutFixtureCreationTests.enable_two_legged_format(
            self
        )

    def assert_invalid_update(self, method, payload, field):
        original_fixtures = self.fixture_snapshot()
        original_ties = self.knockout_snapshot()

        request = getattr(self.client, method)

        response = request(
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

        self.assertEqual(
            self.fixture_snapshot(),
            original_fixtures,
        )

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

    def assert_valid_update(self, method, payload, expected):
        original_fixture = Match.objects.filter(
            pk=self.fixture.pk
        ).values().get()

        original_count = Match.objects.count()
        original_ties = self.knockout_snapshot()

        request = getattr(self.client, method)

        response = request(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        original_fixture.update(expected)

        self.assertEqual(
            Match.objects.filter(
                pk=self.fixture.pk
            ).values().get(),
            original_fixture,
        )

        self.assertEqual(
            Match.objects.count(),
            original_count,
        )

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

        self.tie.refresh_from_db()

        self.assertFalse(self.tie.is_completed)
        self.assertIsNone(self.tie.winner_id)

    def test_patch_kickoff(self):
        new_kickoff = (
            self.fixture.kickoff + timedelta(days=2)
        )

        self.assert_valid_update(
            "patch",
            {"kickoff": new_kickoff.isoformat()},
            {"kickoff": new_kickoff},
        )

    def test_patch_matchweek(self):
        self.assert_valid_update(
            "patch",
            {"matchweek": 2},
            {"matchweek": 2},
        )

    def test_patch_unchanged_tie_assignment(self):
        self.assert_valid_update(
            "patch",
            {"knockout_tie": self.tie.pk},
            {},
        )

    def test_patch_reject_incorrect_home_club(self):
        self.assert_invalid_update(
            "patch",
            {"home_club": self.atletico.pk},
            "knockout_tie",
        )

    def test_patch_reject_incorrect_away_club(self):
        self.assert_invalid_update(
            "patch",
            {"away_club": self.atletico.pk},
            "knockout_tie",
        )

    def test_patch_reject_reversed_clubs(self):
        self.assert_invalid_update(
            "patch",
            {
                "home_club": self.real_madrid.pk,
                "away_club": self.barcelona.pk,
            },
            "knockout_tie",
        )

    def test_patch_reject_null_season(self):
        self.assert_invalid_update(
            "patch",
            {"season": None},
            "season",
        )

    def test_patch_reject_incorrect_season(self):
        self.assert_invalid_update(
            "patch",
            {"season": self.previous_season.pk},
            "season",
        )

    def test_patch_reject_null_leg(self):
        self.assert_invalid_update(
            "patch",
            {"leg": None},
            "leg",
        )

    def test_patch_reject_second_leg_for_single_leg_tie(self):
        self.assert_invalid_update(
            "patch",
            {
                "leg": 2,
                "home_club": self.real_madrid.pk,
                "away_club": self.barcelona.pk,
            },
            "leg",
        )

    def test_patch_reject_duplicate_second_leg(self):
        self.enable_two_legged_format()

        Match.objects.create(
            league=None,
            season=self.season,
            knockout_tie=self.tie,
            home_club=self.real_madrid,
            away_club=self.barcelona,
            kickoff=self.fixture.kickoff + timedelta(days=7),
            status="SCHEDULED",
            leg=2,
        )

        self.assert_invalid_update(
            "patch",
            {
                "leg": 2,
                "home_club": self.real_madrid.pk,
                "away_club": self.barcelona.pk,
            },
            "leg",
        )

    def test_put_valid_fixture_update(self):
        self.assert_valid_update(
            "put",
            {
                **self.update_payload,
                "matchweek": 3,
            },
            {"matchweek": 3},
        )

    def test_put_reject_fixture_detachment(self):
        self.assert_invalid_update(
            "put",
            {
                **self.update_payload,
                "knockout_tie": None,
                "leg": None,
            },
            "knockout_tie",
        )

    def test_put_reject_fixture_reassignment(self):
        self.assert_invalid_update(
            "put",
            {
                **self.update_payload,
                "knockout_tie": self.another_tie.pk,
                "home_club": self.real_madrid.pk,
                "away_club": self.barcelona.pk,
            },
            "knockout_tie",
        )

    def test_put_reject_incorrect_club_order(self):
        self.assert_invalid_update(
            "put",
            {
                **self.update_payload,
                "home_club": self.real_madrid.pk,
                "away_club": self.barcelona.pk,
            },
            "knockout_tie",
        )

    def test_put_reject_incorrect_season(self):
        self.assert_invalid_update(
            "put",
            {
                **self.update_payload,
                "season": self.previous_season.pk,
            },
            "season",
        )

    def test_put_reject_invalid_leg(self):
        self.assert_invalid_update(
            "put",
            {
                **self.update_payload,
                "leg": 3,
            },
            "leg",
        )


class CompletedKnockoutFixtureTests(TestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

        self.fixture = self.create_finished_fixture(
            {
                **self.payload,
                "status": "FINISHED",
                "home_score": 2,
                "away_score": 1,
            }
        )

        self.detail_url = reverse(
            "fixture-detail",
            args=[self.fixture.pk],
        )

        self.update_payload = {
            **self.payload,
            "status": "FINISHED",
            "home_score": 2,
            "away_score": 1,
        }

        self.tie.refresh_from_db()

        self.assertTrue(self.tie.is_completed)
        self.assertEqual(
            self.tie.winner_id,
            self.barcelona.pk,
        )

    def knockout_snapshot(self):
        return KnockoutFixtureCreationTests.knockout_snapshot(
            self
        )

    def fixture_snapshot(self):
        return KnockoutFixtureCreationTests.fixture_snapshot(
            self
        )

    def create_finished_fixture(self, payload):
        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        return Match.objects.get(
            pk=response.data["id"]
        )

    def assert_completed_fixture_protected(
        self,
        method,
        payload,
        fixture=None,
    ):
        fixture = fixture or self.fixture

        original_fixtures = self.fixture_snapshot()
        original_ties = self.knockout_snapshot()

        detail_url = reverse(
            "fixture-detail",
            args=[fixture.pk],
        )

        request = getattr(self.client, method)

        response = request(
            detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn(
            "knockout_tie",
            response.data,
        )

        self.assertIn(
            "already completed",
            str(response.data["knockout_tie"]),
        )

        self.assertEqual(
            self.fixture_snapshot(),
            original_fixtures,
        )

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

        fixture.knockout_tie.refresh_from_db()

        self.assertTrue(
            fixture.knockout_tie.is_completed
        )

        self.assertIsNotNone(
            fixture.knockout_tie.winner_id
        )

    def create_completed_two_legged_tie(self):
        from competitions.models import (
            KnockoutRound,
            KnockoutTie,
        )

        knockout_round = KnockoutRound.objects.create(
            season=self.season,
            name="QUARTER_FINAL",
            order=2,
            tie_format="TWO_LEGGED",
        )

        tie = KnockoutTie.objects.create(
            knockout_round=knockout_round,
            home_club=self.barcelona,
            away_club=self.real_madrid,
        )

        first_payload = {
            **self.payload,
            "knockout_tie": tie.pk,
            "status": "FINISHED",
            "home_score": 2,
            "away_score": 0,
            "leg": 1,
        }

        second_payload = {
            **first_payload,
            "home_club": self.real_madrid.pk,
            "away_club": self.barcelona.pk,
            "home_score": 1,
            "away_score": 1,
            "kickoff": "2027-03-10T20:00:00Z",
            "leg": 2,
        }

        first_leg = self.create_finished_fixture(
            first_payload
        )

        tie.refresh_from_db()

        self.assertFalse(tie.is_completed)
        self.assertIsNone(tie.winner_id)

        second_leg = self.create_finished_fixture(
            second_payload
        )

        tie.refresh_from_db()

        self.assertTrue(tie.is_completed)

        self.assertEqual(
            tie.winner_id,
            self.barcelona.pk,
        )

        return (
            first_leg,
            second_leg,
            first_payload,
            second_payload,
        )

    def test_patch_completed_fixture_kickoff(self):
        self.assert_completed_fixture_protected(
            "patch",
            {
                "kickoff": "2027-02-20T20:00:00Z",
            },
        )

    def test_patch_completed_fixture_matchweek(self):
        self.assert_completed_fixture_protected(
            "patch",
            {"matchweek": 2},
        )

    def test_patch_completed_fixture_status(self):
        self.assert_completed_fixture_protected(
            "patch",
            {"status": "SCHEDULED"},
        )

    def test_patch_completed_fixture_home_score(self):
        self.assert_completed_fixture_protected(
            "patch",
            {"home_score": 3},
        )

    def test_patch_completed_fixture_away_score(self):
        self.assert_completed_fixture_protected(
            "patch",
            {"away_score": 4},
        )

    def test_patch_completed_fixture_penalties(self):
        self.assert_completed_fixture_protected(
            "patch",
            {
                "home_penalties": 4,
                "away_penalties": 5,
            },
        )

    def test_patch_unchanged_completed_fixture(self):
        self.assert_completed_fixture_protected(
            "patch",
            {"home_score": 2},
        )

    def test_put_completed_fixture_scheduling_change(self):
        self.assert_completed_fixture_protected(
            "put",
            {
                **self.update_payload,
                "kickoff": "2027-02-20T20:00:00Z",
            },
        )

    def test_put_completed_fixture_result_change(self):
        self.assert_completed_fixture_protected(
            "put",
            {
                **self.update_payload,
                "home_score": 0,
                "away_score": 3,
            },
        )

    def test_retrieve_completed_fixture(self):
        original_fixtures = self.fixture_snapshot()
        original_ties = self.knockout_snapshot()

        response = self.client.get(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["id"],
            self.fixture.pk,
        )

        self.assertEqual(
            response.data["status"],
            "FINISHED",
        )

        self.assertEqual(
            response.data["home_score"],
            2,
        )

        self.assertEqual(
            response.data["away_score"],
            1,
        )

        self.assertEqual(
            self.fixture_snapshot(),
            original_fixtures,
        )

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

    def test_patch_completed_two_legged_first_leg(self):
        first_leg, _, _, _ = (
            self.create_completed_two_legged_tie()
        )

        self.assert_completed_fixture_protected(
            "patch",
            {"home_score": 0},
            fixture=first_leg,
        )

    def test_patch_completed_two_legged_second_leg(self):
        _, second_leg, _, _ = (
            self.create_completed_two_legged_tie()
        )

        self.assert_completed_fixture_protected(
            "patch",
            {"home_score": 5},
            fixture=second_leg,
        )

    def test_put_completed_two_legged_first_leg(self):
        first_leg, _, first_payload, _ = (
            self.create_completed_two_legged_tie()
        )

        self.assert_completed_fixture_protected(
            "put",
            {
                **first_payload,
                "home_score": 0,
                "away_score": 3,
            },
            fixture=first_leg,
        )

    def test_put_completed_two_legged_second_leg(self):
        _, second_leg, _, second_payload = (
            self.create_completed_two_legged_tie()
        )

        self.assert_completed_fixture_protected(
            "put",
            {
                **second_payload,
                "home_score": 5,
                "away_score": 0,
            },
            fixture=second_leg,
        )


class KnockoutFixtureDeletionTests(TestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

        self.enable_two_legged_format()

        self.first_leg = self.assert_valid_creation(
            self.payload
        )

        self.second_leg = self.assert_valid_creation(
            self.second_leg_payload()
        )

    def knockout_snapshot(self):
        return KnockoutFixtureCreationTests.knockout_snapshot(
            self
        )

    def fixture_snapshot(self):
        return KnockoutFixtureCreationTests.fixture_snapshot(
            self
        )

    def enable_two_legged_format(self):
        KnockoutFixtureCreationTests.enable_two_legged_format(
            self
        )

    def second_leg_payload(self):
        return KnockoutFixtureCreationTests.second_leg_payload(
            self
        )

    def assert_valid_creation(self, payload):
        return KnockoutFixtureCreationTests.assert_valid_creation(
            self,
            payload,
        )

    def fixture_url(self, fixture_id):
        return reverse(
            "fixture-detail",
            args=[fixture_id],
        )

    def finish_fixture(self, fixture, home_score, away_score):
        response = self.client.patch(
            self.fixture_url(fixture.pk),
            {
                "status": "FINISHED",
                "home_score": home_score,
                "away_score": away_score,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        fixture.refresh_from_db()
        self.tie.refresh_from_db()

    def finish_first_leg(self):
        self.finish_fixture(
            self.first_leg,
            2,
            0,
        )

        self.assertFalse(self.tie.is_completed)
        self.assertIsNone(self.tie.winner_id)

    def complete_tie(self):
        self.finish_first_leg()

        self.finish_fixture(
            self.second_leg,
            1,
            1,
        )

        self.assertTrue(self.tie.is_completed)

        self.assertEqual(
            self.tie.winner_id,
            self.barcelona.pk,
        )

    def assert_valid_deletion(self, fixture):
        original_fixtures = self.fixture_snapshot()
        original_ties = self.knockout_snapshot()

        expected_fixtures = [
            record
            for record in original_fixtures
            if record["id"] != fixture.pk
        ]

        response = self.client.delete(
            self.fixture_url(fixture.pk)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Match.objects.filter(
                pk=fixture.pk
            ).exists()
        )

        self.assertEqual(
            self.fixture_snapshot(),
            expected_fixtures,
        )

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

        self.tie.refresh_from_db()

        self.assertFalse(self.tie.is_completed)
        self.assertIsNone(self.tie.winner_id)

    def assert_rejected_deletion(
        self,
        fixture_id,
        expected_status,
        error_field=None,
    ):
        original_fixtures = self.fixture_snapshot()
        original_ties = self.knockout_snapshot()

        response = self.client.delete(
            self.fixture_url(fixture_id)
        )

        self.assertEqual(
            response.status_code,
            expected_status,
            response.data,
        )

        if error_field is not None:
            self.assertIn(
                error_field,
                response.data,
            )

        self.assertEqual(
            self.fixture_snapshot(),
            original_fixtures,
        )

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

    def test_delete_scheduled_first_leg(self):
        self.assert_valid_deletion(
            self.first_leg
        )

    def test_delete_scheduled_second_leg(self):
        self.assert_valid_deletion(
            self.second_leg
        )

    def test_delete_finished_first_leg_of_active_tie(self):
        self.finish_first_leg()

        self.assert_valid_deletion(
            self.first_leg
        )

    def test_delete_second_leg_after_first_leg_finishes(self):
        self.finish_first_leg()

        self.assert_valid_deletion(
            self.second_leg
        )

        self.first_leg.refresh_from_db()

        self.assertEqual(
            self.first_leg.status,
            "FINISHED",
        )

        self.assertEqual(
            self.first_leg.home_score,
            2,
        )

    def test_recreate_deleted_first_leg(self):
        self.assert_valid_deletion(
            self.first_leg
        )

        replacement = self.assert_valid_creation(
            self.payload
        )

        self.assertNotEqual(
            replacement.pk,
            self.first_leg.pk,
        )

        self.assertEqual(
            Match.objects.filter(
                knockout_tie=self.tie
            ).count(),
            2,
        )

    def test_recreate_deleted_second_leg(self):
        self.assert_valid_deletion(
            self.second_leg
        )

        replacement = self.assert_valid_creation(
            self.second_leg_payload()
        )

        self.assertNotEqual(
            replacement.pk,
            self.second_leg.pk,
        )

        self.assertEqual(
            Match.objects.filter(
                knockout_tie=self.tie
            ).count(),
            2,
        )

    def test_reject_delete_completed_first_leg(self):
        self.complete_tie()

        self.assert_rejected_deletion(
            self.first_leg.pk,
            status.HTTP_400_BAD_REQUEST,
            "knockout_tie",
        )

    def test_reject_delete_completed_second_leg(self):
        self.complete_tie()

        self.assert_rejected_deletion(
            self.second_leg.pk,
            status.HTTP_400_BAD_REQUEST,
            "knockout_tie",
        )

    def test_delete_nonexistent_fixture(self):
        self.assert_rejected_deletion(
            999999,
            status.HTTP_404_NOT_FOUND,
        )

    def test_delete_same_fixture_twice(self):
        self.assert_valid_deletion(
            self.first_leg
        )

        self.assert_rejected_deletion(
            self.first_leg.pk,
            status.HTTP_404_NOT_FOUND,
        )

    def test_delete_fixture_without_affecting_another_tie(self):
        from competitions.models import (
            KnockoutRound,
            KnockoutTie,
        )

        another_round = KnockoutRound.objects.create(
            season=self.season,
            name="QUARTER_FINAL",
            order=2,
            tie_format="SINGLE_LEG",
        )

        another_tie = KnockoutTie.objects.create(
            knockout_round=another_round,
            home_club=self.barcelona,
            away_club=self.real_madrid,
        )

        another_fixture = Match.objects.create(
            season=self.season,
            knockout_tie=another_tie,
            home_club=self.barcelona,
            away_club=self.real_madrid,
            kickoff=self.first_leg.kickoff,
            status="SCHEDULED",
            leg=1,
        )

        self.assert_valid_deletion(
            self.first_leg
        )

        self.assertTrue(
            Match.objects.filter(
                pk=another_fixture.pk
            ).exists()
        )

        another_tie.refresh_from_db()

        self.assertFalse(
            another_tie.is_completed
        )

        self.assertIsNone(
            another_tie.winner_id
        )

    def test_delete_both_fixtures_of_active_tie(self):
        self.assert_valid_deletion(
            self.first_leg
        )

        self.assert_valid_deletion(
            self.second_leg
        )

        self.assertFalse(
            Match.objects.filter(
                knockout_tie=self.tie
            ).exists()
        )

        self.tie.refresh_from_db()

        self.assertFalse(self.tie.is_completed)
        self.assertIsNone(self.tie.winner_id)


class KnockoutFixtureResultProcessingTests(TestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

    def knockout_snapshot(self):
        return KnockoutFixtureCreationTests.knockout_snapshot(
            self
        )

    def fixture_snapshot(self):
        return KnockoutFixtureCreationTests.fixture_snapshot(
            self
        )

    def enable_two_legged_format(self):
        KnockoutFixtureCreationTests.enable_two_legged_format(
            self
        )

    def second_leg_payload(self):
        return KnockoutFixtureCreationTests.second_leg_payload(
            self
        )

    def assert_valid_creation(self, payload):
        return KnockoutFixtureCreationTests.assert_valid_creation(
            self,
            payload,
        )

    def create_single_leg(self):
        return self.assert_valid_creation(
            self.payload
        )

    def create_two_legs(self):
        self.enable_two_legged_format()

        first_leg = self.assert_valid_creation(
            self.payload
        )

        second_leg = self.assert_valid_creation(
            self.second_leg_payload()
        )

        return first_leg, second_leg

    def fixture_url(self, fixture):
        return reverse(
            "fixture-detail",
            args=[fixture.pk],
        )

    def submit_result(
        self,
        fixture,
        home_score,
        away_score,
        **extra_fields,
    ):
        original_count = Match.objects.count()

        payload = {
            "status": "FINISHED",
            "home_score": home_score,
            "away_score": away_score,
            **extra_fields,
        }

        response = self.client.patch(
            self.fixture_url(fixture),
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        fixture.refresh_from_db()

        for field, value in payload.items():
            self.assertEqual(
                getattr(fixture, field),
                value,
            )

        self.assertEqual(
            Match.objects.count(),
            original_count,
        )

        self.tie.refresh_from_db()

    def assert_tie_active(self):
        self.tie.refresh_from_db()

        self.assertFalse(
            self.tie.is_completed
        )

        self.assertIsNone(
            self.tie.winner_id
        )

    def assert_tie_winner(self, club):
        self.tie.refresh_from_db()

        self.assertTrue(
            self.tie.is_completed
        )

        self.assertEqual(
            self.tie.winner_id,
            club.pk,
        )

    def assert_aggregate(
        self,
        home_aggregate,
        away_aggregate,
        matches_played,
    ):
        from competitions.knockout import (
            calculate_aggregate,
        )

        result = calculate_aggregate(
            self.tie
        )

        self.assertEqual(
            result["home_aggregate"],
            home_aggregate,
        )

        self.assertEqual(
            result["away_aggregate"],
            away_aggregate,
        )

        self.assertEqual(
            result["matches_played"],
            matches_played,
        )

    def test_single_leg_home_victory(self):
        fixture = self.create_single_leg()

        self.submit_result(
            fixture, 3, 1
        )

        self.assert_tie_winner(
            self.barcelona
        )

        self.assert_aggregate(3, 1, 1)

    def test_single_leg_away_victory(self):
        fixture = self.create_single_leg()

        self.submit_result(
            fixture, 0, 2
        )

        self.assert_tie_winner(
            self.real_madrid
        )

        self.assert_aggregate(0, 2, 1)

    def test_single_leg_draw_remains_active(self):
        fixture = self.create_single_leg()

        self.submit_result(
            fixture, 1, 1
        )

        self.assert_tie_active()
        self.assert_aggregate(1, 1, 1)

    def test_single_leg_home_penalty_victory(self):
        fixture = self.create_single_leg()

        self.submit_result(
            fixture, 1, 1
        )

        self.assert_tie_active()

        self.submit_result(
            fixture,
            1,
            1,
            home_penalties=5,
            away_penalties=4,
        )

        self.assert_tie_winner(
            self.barcelona
        )

        self.assert_aggregate(1, 1, 1)

    def test_single_leg_away_penalty_victory(self):
        fixture = self.create_single_leg()

        self.submit_result(
            fixture,
            0,
            0,
            home_penalties=3,
            away_penalties=4,
        )

        self.assert_tie_winner(
            self.real_madrid
        )

        self.assert_aggregate(0, 0, 1)

    def test_incomplete_penalties_remain_active(self):
        fixture = self.create_single_leg()

        self.submit_result(
            fixture,
            1,
            1,
            home_penalties=4,
            away_penalties=None,
        )

        self.assert_tie_active()

    def test_equal_penalties_remain_active(self):
        fixture = self.create_single_leg()

        self.submit_result(
            fixture,
            1,
            1,
            home_penalties=4,
            away_penalties=4,
        )

        self.assert_tie_active()

    def test_first_leg_only_remains_active(self):
        first_leg, _ = self.create_two_legs()

        self.submit_result(
            first_leg, 3, 0
        )

        self.assert_tie_active()
        self.assert_aggregate(3, 0, 1)

    def test_two_legged_home_aggregate_victory(self):
        first_leg, second_leg = self.create_two_legs()

        self.submit_result(
            first_leg, 3, 0
        )

        self.assert_tie_active()

        self.submit_result(
            second_leg, 2, 1
        )

        self.assert_tie_winner(
            self.barcelona
        )

        self.assert_aggregate(4, 2, 2)

    def test_two_legged_away_aggregate_victory(self):
        first_leg, second_leg = self.create_two_legs()

        self.submit_result(
            first_leg, 2, 1
        )

        self.assert_tie_active()

        self.submit_result(
            second_leg, 3, 0
        )

        self.assert_tie_winner(
            self.real_madrid
        )

        self.assert_aggregate(2, 4, 2)

    def test_equal_aggregate_remains_active(self):
        first_leg, second_leg = self.create_two_legs()

        self.submit_result(
            first_leg, 2, 1
        )

        self.submit_result(
            second_leg, 2, 1
        )

        self.assert_tie_active()
        self.assert_aggregate(3, 3, 2)

    def test_second_leg_home_penalty_victory(self):
        first_leg, second_leg = self.create_two_legs()

        self.submit_result(
            first_leg, 2, 1
        )

        self.submit_result(
            second_leg,
            2,
            1,
            home_penalties=5,
            away_penalties=4,
        )

        self.assert_tie_winner(
            self.real_madrid
        )

        self.assert_aggregate(3, 3, 2)

    def test_second_leg_away_penalty_victory(self):
        first_leg, second_leg = self.create_two_legs()

        self.submit_result(
            first_leg, 2, 1
        )

        self.submit_result(
            second_leg,
            2,
            1,
            home_penalties=3,
            away_penalties=5,
        )

        self.assert_tie_winner(
            self.barcelona
        )

        self.assert_aggregate(3, 3, 2)

    def test_second_leg_finished_first_remains_active(self):
        _, second_leg = self.create_two_legs()

        self.submit_result(
            second_leg, 3, 0
        )

        self.assert_tie_active()
        self.assert_aggregate(0, 3, 1)

    def test_first_leg_finished_last_completes_tie(self):
        first_leg, second_leg = self.create_two_legs()

        self.submit_result(
            second_leg, 1, 0
        )

        self.assert_tie_active()

        self.submit_result(
            first_leg, 3, 0
        )

        self.assert_tie_winner(
            self.barcelona
        )

        self.assert_aggregate(3, 1, 2)

    def test_live_scores_do_not_complete_tie(self):
        fixture = self.create_single_leg()

        response = self.client.patch(
            self.fixture_url(fixture),
            {
                "status": "LIVE",
                "home_score": 3,
                "away_score": 0,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        fixture.refresh_from_db()

        self.assertEqual(
            fixture.status,
            "LIVE",
        )

        self.assertEqual(
            fixture.home_score,
            3,
        )

        self.assertEqual(
            fixture.away_score,
            0,
        )

        self.assert_tie_active()
        self.assert_aggregate(0, 0, 0)

    def test_put_finished_single_leg_result(self):
        fixture = self.create_single_leg()

        response = self.client.put(
            self.fixture_url(fixture),
            {
                **self.payload,
                "status": "FINISHED",
                "home_score": 2,
                "away_score": 0,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        fixture.refresh_from_db()

        self.assertEqual(
            fixture.status,
            "FINISHED",
        )

        self.assertEqual(
            fixture.home_score,
            2,
        )

        self.assertEqual(
            fixture.away_score,
            0,
        )

        self.assert_tie_winner(
            self.barcelona
        )

        self.assert_aggregate(2, 0, 1)

    def test_invalid_finished_result_preserves_state(self):
        fixture = self.create_single_leg()

        original_fixtures = self.fixture_snapshot()
        original_ties = self.knockout_snapshot()

        response = self.client.patch(
            self.fixture_url(fixture),
            {
                "status": "FINISHED",
                "home_score": 2,
                "away_score": None,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn(
            "status",
            response.data,
        )

        self.assertEqual(
            self.fixture_snapshot(),
            original_fixtures,
        )

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

        self.assert_tie_active()




class FixtureClubRelationshipTests(TestCase):

    def setUp(self):
        FixtureAPITests.setUp(self)

    def fixture_snapshot(self):
        return list(
            Match.objects.order_by("pk").values()
        )

    def create_fixture(
        self,
        home_club,
        away_club,
        **extra_fields,
    ):
        return Match.objects.create(
            league=self.league,
            season=self.season,
            home_club=home_club,
            away_club=away_club,
            kickoff=self.fixture.kickoff,
            **extra_fields,
        )

    def assert_club_cascade(self, club, use_api=False):
        club_id = club.pk

        original_fixtures = self.fixture_snapshot()

        expected_fixtures = [
            record
            for record in original_fixtures
            if record["home_club_id"] != club_id
            and record["away_club_id"] != club_id
        ]

        expected_club_ids = set(
            Club.objects.exclude(
                pk=club_id
            ).values_list("pk", flat=True)
        )

        expected_entry_ids = set(
            CompetitionEntry.objects.exclude(
                club_id=club_id
            ).values_list("pk", flat=True)
        )

        if use_api:
            response = self.client.delete(
                reverse(
                    "club-detail",
                    args=[club_id],
                )
            )

            self.assertEqual(
                response.status_code,
                status.HTTP_204_NO_CONTENT,
            )

        else:
            club.delete()

        self.assertFalse(
            Club.objects.filter(
                pk=club_id
            ).exists()
        )

        self.assertEqual(
            self.fixture_snapshot(),
            expected_fixtures,
        )

        self.assertEqual(
            set(
                Club.objects.values_list(
                    "pk",
                    flat=True,
                )
            ),
            expected_club_ids,
        )

        self.assertEqual(
            set(
                CompetitionEntry.objects.values_list(
                    "pk",
                    flat=True,
                )
            ),
            expected_entry_ids,
        )

        self.assertTrue(
            League.objects.filter(
                pk=self.league.pk
            ).exists()
        )

        self.assertTrue(
            Season.objects.filter(
                pk=self.season.pk
            ).exists()
        )

        self.assertTrue(
            Competition.objects.filter(
                pk=self.competition.pk
            ).exists()
        )

    def test_forward_home_club_relationship(self):
        self.assertEqual(
            self.fixture.home_club,
            self.liverpool,
        )

        self.assertEqual(
            self.fixture.home_club_id,
            self.liverpool.pk,
        )

    def test_forward_away_club_relationship(self):
        self.assertEqual(
            self.fixture.away_club,
            self.arsenal,
        )

        self.assertEqual(
            self.fixture.away_club_id,
            self.arsenal.pk,
        )

    def test_reverse_home_matches_relationship(self):
        additional_fixture = self.create_fixture(
            self.liverpool,
            self.chelsea,
        )

        self.create_fixture(
            self.chelsea,
            self.liverpool,
        )

        self.assertCountEqual(
            self.liverpool.home_matches.values_list(
                "pk",
                flat=True,
            ),
            [
                self.fixture.pk,
                additional_fixture.pk,
            ],
        )

    def test_reverse_away_matches_relationship(self):
        additional_fixture = self.create_fixture(
            self.chelsea,
            self.arsenal,
        )

        self.create_fixture(
            self.arsenal,
            self.chelsea,
        )

        self.assertCountEqual(
            self.arsenal.away_matches.values_list(
                "pk",
                flat=True,
            ),
            [
                self.fixture.pk,
                additional_fixture.pk,
            ],
        )

    def test_delete_home_club_cascades_fixture(self):
        fixture_id = self.fixture.pk

        self.assert_club_cascade(
            self.liverpool
        )

        self.assertFalse(
            Match.objects.filter(
                pk=fixture_id
            ).exists()
        )

    def test_delete_away_club_cascades_fixture(self):
        fixture_id = self.fixture.pk

        self.assert_club_cascade(
            self.arsenal
        )

        self.assertFalse(
            Match.objects.filter(
                pk=fixture_id
            ).exists()
        )

    def test_delete_club_cascades_finished_fixture(self):
        self.fixture.status = "FINISHED"
        self.fixture.home_score = 3
        self.fixture.away_score = 1

        self.fixture.save(
            update_fields=[
                "status",
                "home_score",
                "away_score",
            ]
        )

        fixture_id = self.fixture.pk

        self.assert_club_cascade(
            self.liverpool
        )

        self.assertFalse(
            Match.objects.filter(
                pk=fixture_id
            ).exists()
        )

    def test_delete_club_cascades_multiple_fixtures(self):
        second_fixture = self.create_fixture(
            self.chelsea,
            self.liverpool,
            status="FINISHED",
            home_score=1,
            away_score=2,
        )

        third_fixture = self.create_fixture(
            self.liverpool,
            self.chelsea,
            status="POSTPONED",
        )

        fixture_ids = [
            self.fixture.pk,
            second_fixture.pk,
            third_fixture.pk,
        ]

        self.assert_club_cascade(
            self.liverpool
        )

        self.assertFalse(
            Match.objects.filter(
                pk__in=fixture_ids
            ).exists()
        )

    def test_delete_unrelated_club_preserves_fixture(self):
        original_fixtures = self.fixture_snapshot()

        self.assert_club_cascade(
            self.chelsea
        )

        self.assertEqual(
            self.fixture_snapshot(),
            original_fixtures,
        )

    def test_delete_fixture_preserves_both_clubs(self):
        home_club_id = self.liverpool.pk
        away_club_id = self.arsenal.pk
        fixture_id = self.fixture.pk

        original_entries = list(
            CompetitionEntry.objects.order_by(
                "pk"
            ).values()
        )

        self.fixture.delete()

        self.assertFalse(
            Match.objects.filter(
                pk=fixture_id
            ).exists()
        )

        self.assertTrue(
            Club.objects.filter(
                pk=home_club_id
            ).exists()
        )

        self.assertTrue(
            Club.objects.filter(
                pk=away_club_id
            ).exists()
        )

        self.assertEqual(
            list(
                CompetitionEntry.objects.order_by(
                    "pk"
                ).values()
            ),
            original_entries,
        )

    def test_api_delete_home_club_cascades_fixture(self):
        self.assert_club_cascade(
            self.liverpool,
            use_api=True,
        )

    def test_api_delete_away_club_cascades_fixture(self):
        self.assert_club_cascade(
            self.arsenal,
            use_api=True,
        )

    def test_api_retrieve_cascaded_fixture_returns_404(self):
        self.assert_club_cascade(
            self.liverpool,
            use_api=True,
        )

        response = self.client.get(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_delete_club_preserves_unrelated_fixtures(self):
        unrelated_fixture = self.create_fixture(
            self.arsenal,
            self.chelsea,
            status="FINISHED",
            home_score=2,
            away_score=2,
        )

        original_fixture = Match.objects.filter(
            pk=unrelated_fixture.pk
        ).values().get()

        self.assert_club_cascade(
            self.liverpool
        )

        self.assertEqual(
            Match.objects.filter(
                pk=unrelated_fixture.pk
            ).values().get(),
            original_fixture,
        )


class FixtureLeagueRelationshipTests(TestCase):

    def setUp(self):
        FixtureAPITests.setUp(self)

        self.referenced_league = League.objects.create(
            name="Test Reference League",
            country="England",
            code="TRL",
        )

        self.fixture.league = self.referenced_league
        self.fixture.save(update_fields=["league"])

    def fixture_snapshot(self):
        return Match.objects.filter(
            pk=self.fixture.pk
        ).values().get()

    def create_additional_fixture(self):
        return Match.objects.create(
            league=self.referenced_league,
            season=self.season,
            home_club=self.arsenal,
            away_club=self.chelsea,
            kickoff=self.fixture.kickoff,
            status="SCHEDULED",
            matchweek=2,
        )

    def assert_fixture_preserved_after_league_deletion(
        self,
        original_fixture,
    ):
        expected = original_fixture.copy()
        expected["league_id"] = None

        self.assertEqual(
            self.fixture_snapshot(),
            expected,
        )

        self.fixture.refresh_from_db()

        self.assertIsNone(self.fixture.league)

        self.assertTrue(
            Club.objects.filter(
                pk=self.liverpool.pk
            ).exists()
        )

        self.assertTrue(
            Club.objects.filter(
                pk=self.arsenal.pk
            ).exists()
        )

        self.assertTrue(
            Season.objects.filter(
                pk=self.season.pk
            ).exists()
        )

    def test_forward_league_relationship(self):
        self.assertEqual(
            self.fixture.league,
            self.referenced_league,
        )

        self.assertEqual(
            self.fixture.league_id,
            self.referenced_league.pk,
        )

    def test_reverse_league_relationship(self):
        additional_fixture = self.create_additional_fixture()

        self.assertCountEqual(
            self.referenced_league.matches.values_list(
                "pk",
                flat=True,
            ),
            [
                self.fixture.pk,
                additional_fixture.pk,
            ],
        )

    def test_reverse_league_relationship_isolation(self):
        unrelated_fixture = Match.objects.create(
            league=self.league,
            season=self.season,
            home_club=self.arsenal,
            away_club=self.chelsea,
            kickoff=self.fixture.kickoff,
            status="SCHEDULED",
        )

        self.assertCountEqual(
            self.referenced_league.matches.values_list(
                "pk",
                flat=True,
            ),
            [self.fixture.pk],
        )

        self.assertNotIn(
            unrelated_fixture.pk,
            self.referenced_league.matches.values_list(
                "pk",
                flat=True,
            ),
        )

    def test_delete_referenced_league_preserves_fixture(self):
        original_fixture = self.fixture_snapshot()
        league_id = self.referenced_league.pk
        original_count = Match.objects.count()

        self.referenced_league.delete()

        self.assertFalse(
            League.objects.filter(
                pk=league_id
            ).exists()
        )

        self.assertEqual(
            Match.objects.count(),
            original_count,
        )

        self.assert_fixture_preserved_after_league_deletion(
            original_fixture
        )

    def test_delete_league_preserves_multiple_fixtures(self):
        additional_fixture = self.create_additional_fixture()

        original_fixtures = list(
            Match.objects.order_by("pk").values()
        )

        league_id = self.referenced_league.pk

        for record in original_fixtures:
            if record["league_id"] == league_id:
                record["league_id"] = None

        self.referenced_league.delete()

        self.assertEqual(
            list(
                Match.objects.order_by("pk").values()
            ),
            original_fixtures,
        )

        additional_fixture.refresh_from_db()

        self.assertIsNone(
            additional_fixture.league_id
        )

    def test_delete_league_preserves_finished_result(self):
        self.fixture.status = "FINISHED"
        self.fixture.home_score = 3
        self.fixture.away_score = 1

        self.fixture.save(
            update_fields=[
                "status",
                "home_score",
                "away_score",
            ]
        )

        original_fixture = self.fixture_snapshot()

        self.referenced_league.delete()

        self.assert_fixture_preserved_after_league_deletion(
            original_fixture
        )

        self.assertEqual(
            self.fixture.status,
            "FINISHED",
        )

        self.assertEqual(self.fixture.home_score, 3)
        self.assertEqual(self.fixture.away_score, 1)

    def test_delete_unrelated_league_preserves_fixture(self):
        unrelated_league = League.objects.create(
            name="Unrelated League",
            country="Spain",
            code="URL",
        )

        original_fixture = self.fixture_snapshot()

        unrelated_league.delete()

        self.assertEqual(
            self.fixture_snapshot(),
            original_fixture,
        )

    def test_delete_fixture_preserves_league(self):
        league_id = self.referenced_league.pk
        fixture_id = self.fixture.pk

        self.fixture.delete()

        self.assertFalse(
            Match.objects.filter(
                pk=fixture_id
            ).exists()
        )

        self.assertTrue(
            League.objects.filter(
                pk=league_id
            ).exists()
        )

        self.assertFalse(
            self.referenced_league.matches.exists()
        )

    def test_api_delete_referenced_league(self):
        original_fixture = self.fixture_snapshot()
        league_id = self.referenced_league.pk

        response = self.client.delete(
            reverse(
                "league-detail",
                args=[league_id],
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            League.objects.filter(
                pk=league_id
            ).exists()
        )

        self.assert_fixture_preserved_after_league_deletion(
            original_fixture
        )

    def test_api_retrieve_fixture_after_league_deletion(self):
        self.referenced_league.delete()

        response = self.client.get(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["id"],
            self.fixture.pk,
        )

        self.assertIsNone(
            response.data["league"]
        )

        self.assertEqual(
            response.data["home_club"],
            self.liverpool.pk,
        )

        self.assertEqual(
            response.data["away_club"],
            self.arsenal.pk,
        )


class FixtureSeasonRelationshipTests(TestCase):

    def setUp(self):
        FixtureAPITests.setUp(self)

        self.previous_season = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 8, 15),
            end_date=date(2026, 5, 23),
        )

    def database_snapshot(self):
        return {
            "fixtures": list(
                Match.objects.order_by("pk").values()
            ),
            "seasons": list(
                Season.objects.order_by("pk").values()
            ),
            "competitions": list(
                Competition.objects.order_by("pk").values()
            ),
            "entries": list(
                CompetitionEntry.objects.order_by("pk").values()
            ),
            "clubs": list(
                Club.objects.order_by("pk").values()
            ),
        }

    def create_additional_fixture(self, season=None):
        return Match.objects.create(
            league=self.league,
            season=season or self.season,
            home_club=self.arsenal,
            away_club=self.chelsea,
            kickoff=self.fixture.kickoff,
            status="SCHEDULED",
            matchweek=2,
        )

    def assert_protected_deletion(self, instance):
        from django.db.models.deletion import ProtectedError
        from django.db import transaction

        original_state = self.database_snapshot()

        with self.assertRaises(ProtectedError):
            with transaction.atomic():
                instance.delete()

        self.assertEqual(
            self.database_snapshot(),
            original_state,
        )

    def assert_protected_api_deletion(self, url):
        original_state = self.database_snapshot()

        response = self.client.delete(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertEqual(
            self.database_snapshot(),
            original_state,
        )

    def test_forward_season_relationship(self):
        self.assertEqual(
            self.fixture.season,
            self.season,
        )

        self.assertEqual(
            self.fixture.season_id,
            self.season.pk,
        )

    def test_reverse_season_relationship(self):
        additional_fixture = self.create_additional_fixture()

        self.assertCountEqual(
            self.season.matches.values_list(
                "pk",
                flat=True,
            ),
            [
                self.fixture.pk,
                additional_fixture.pk,
            ],
        )

    def test_reverse_season_relationship_isolation(self):
        for club in (self.arsenal, self.chelsea):
            CompetitionEntry.objects.create(
                season=self.previous_season,
                club=club,
            )

        previous_fixture = self.create_additional_fixture(
            season=self.previous_season
        )

        self.assertCountEqual(
            self.season.matches.values_list(
                "pk",
                flat=True,
            ),
            [self.fixture.pk],
        )

        self.assertCountEqual(
            self.previous_season.matches.values_list(
                "pk",
                flat=True,
            ),
            [previous_fixture.pk],
        )

    def test_delete_season_with_scheduled_fixture(self):
        self.assertEqual(
            self.fixture.status,
            "SCHEDULED",
        )

        self.assert_protected_deletion(
            self.season
        )

    def test_delete_season_with_finished_fixture(self):
        self.fixture.status = "FINISHED"
        self.fixture.home_score = 3
        self.fixture.away_score = 1

        self.fixture.save(
            update_fields=[
                "status",
                "home_score",
                "away_score",
            ]
        )

        self.assert_protected_deletion(
            self.season
        )

        self.fixture.refresh_from_db()

        self.assertEqual(self.fixture.home_score, 3)
        self.assertEqual(self.fixture.away_score, 1)

    def test_delete_season_with_cancelled_fixture(self):
        self.fixture.status = "CANCELLED"

        self.fixture.save(
            update_fields=["status"]
        )

        self.assert_protected_deletion(
            self.season
        )

    def test_delete_season_with_multiple_fixtures(self):
        self.create_additional_fixture()

        self.assertEqual(
            self.season.matches.count(),
            2,
        )

        self.assert_protected_deletion(
            self.season
        )

    def test_delete_unrelated_empty_season(self):
        season_id = self.previous_season.pk

        expected_state = self.database_snapshot()

        expected_state["seasons"] = [
            record
            for record in expected_state["seasons"]
            if record["id"] != season_id
        ]

        self.previous_season.delete()

        self.assertFalse(
            Season.objects.filter(
                pk=season_id
            ).exists()
        )

        self.assertEqual(
            self.database_snapshot(),
            expected_state,
        )

    def test_delete_fixture_preserves_season(self):
        season_id = self.season.pk
        fixture_id = self.fixture.pk

        expected_state = self.database_snapshot()

        expected_state["fixtures"] = [
            record
            for record in expected_state["fixtures"]
            if record["id"] != fixture_id
        ]

        self.fixture.delete()

        self.assertTrue(
            Season.objects.filter(
                pk=season_id
            ).exists()
        )

        self.assertEqual(
            self.database_snapshot(),
            expected_state,
        )

    def test_delete_season_after_removing_fixtures(self):
        season_id = self.season.pk

        self.fixture.delete()

        expected_state = self.database_snapshot()

        expected_state["seasons"] = [
            record
            for record in expected_state["seasons"]
            if record["id"] != season_id
        ]

        expected_state["entries"] = [
            record
            for record in expected_state["entries"]
            if record["season_id"] != season_id
        ]

        self.season.delete()

        self.assertFalse(
            Season.objects.filter(
                pk=season_id
            ).exists()
        )

        self.assertEqual(
            self.database_snapshot(),
            expected_state,
        )

    def test_api_delete_protected_season(self):
        self.assert_protected_api_deletion(
            reverse(
                "season-detail",
                args=[self.season.pk],
            )
        )

    def test_delete_competition_with_protected_season(self):
        self.assert_protected_deletion(
            self.competition
        )

    def test_api_delete_competition_with_protected_season(self):
        self.assert_protected_api_deletion(
            reverse(
                "competition-detail",
                args=[self.competition.pk],
            )
        )

    def test_delete_season_after_detaching_fixture(self):
        season_id = self.season.pk

        self.fixture.season = None

        self.fixture.save(
            update_fields=["season"]
        )

        expected_state = self.database_snapshot()

        expected_state["seasons"] = [
            record
            for record in expected_state["seasons"]
            if record["id"] != season_id
        ]

        expected_state["entries"] = [
            record
            for record in expected_state["entries"]
            if record["season_id"] != season_id
        ]

        self.season.delete()

        self.fixture.refresh_from_db()

        self.assertIsNone(
            self.fixture.season_id
        )

        self.assertFalse(
            Season.objects.filter(
                pk=season_id
            ).exists()
        )

        self.assertEqual(
            self.database_snapshot(),
            expected_state,
        )


class FixtureKnockoutRelationshipTests(TestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

        self.fixture = self.assert_valid_creation(
            self.payload
        )

        self.detail_url = reverse(
            "fixture-detail",
            args=[self.fixture.pk],
        )

    def knockout_snapshot(self):
        return KnockoutFixtureCreationTests.knockout_snapshot(
            self
        )

    def fixture_snapshot(self):
        return KnockoutFixtureCreationTests.fixture_snapshot(
            self
        )

    def assert_valid_creation(self, payload):
        return KnockoutFixtureCreationTests.assert_valid_creation(
            self,
            payload,
        )

    def enable_two_legged_format(self):
        KnockoutFixtureCreationTests.enable_two_legged_format(
            self
        )

    def second_leg_payload(self):
        return KnockoutFixtureCreationTests.second_leg_payload(
            self
        )

    def database_snapshot(self):
        from competitions.models import (
            KnockoutRound,
            KnockoutTie,
        )

        return {
            "fixtures": self.fixture_snapshot(),
            "ties": list(
                KnockoutTie.objects.order_by("pk").values()
            ),
            "rounds": list(
                KnockoutRound.objects.order_by("pk").values()
            ),
            "clubs": list(
                Club.objects.order_by("pk").values()
            ),
            "entries": list(
                CompetitionEntry.objects.order_by("pk").values()
            ),
            "seasons": list(
                Season.objects.order_by("pk").values()
            ),
        }

    def complete_tie(self):
        response = self.client.patch(
            self.detail_url,
            {
                "status": "FINISHED",
                "home_score": 3,
                "away_score": 1,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.fixture.refresh_from_db()
        self.tie.refresh_from_db()

        self.assertTrue(self.tie.is_completed)

        self.assertEqual(
            self.tie.winner_id,
            self.barcelona.pk,
        )

    def assert_protected_club_deletion(self, club):
        from django.db import transaction
        from django.db.models.deletion import ProtectedError

        original_state = self.database_snapshot()

        with self.assertRaises(ProtectedError):
            with transaction.atomic():
                club.delete()

        self.assertEqual(
            self.database_snapshot(),
            original_state,
        )

    def assert_tie_detachment(self):
        from competitions.models import KnockoutTie

        tie_id = self.tie.pk

        expected_state = self.database_snapshot()

        expected_state["ties"] = [
            record
            for record in expected_state["ties"]
            if record["id"] != tie_id
        ]

        for record in expected_state["fixtures"]:
            if record["knockout_tie_id"] == tie_id:
                record["knockout_tie_id"] = None

        self.tie.delete()

        self.assertFalse(
            KnockoutTie.objects.filter(
                pk=tie_id
            ).exists()
        )

        self.assertEqual(
            self.database_snapshot(),
            expected_state,
        )

        self.fixture.refresh_from_db()

        self.assertIsNone(
            self.fixture.knockout_tie_id
        )

        self.assertEqual(self.fixture.leg, 1)

    def test_forward_knockout_tie_relationship(self):
        self.assertEqual(
            self.fixture.knockout_tie,
            self.tie,
        )

        self.assertEqual(
            self.fixture.knockout_tie_id,
            self.tie.pk,
        )

    def test_reverse_knockout_fixture_relationship(self):
        self.enable_two_legged_format()

        second_leg = self.assert_valid_creation(
            self.second_leg_payload()
        )

        self.assertCountEqual(
            self.tie.matches.values_list(
                "pk",
                flat=True,
            ),
            [
                self.fixture.pk,
                second_leg.pk,
            ],
        )

    def test_delete_active_tie_detaches_fixture(self):
        self.assertFalse(self.tie.is_completed)

        self.assert_tie_detachment()

        self.assertEqual(
            self.fixture.status,
            "SCHEDULED",
        )

    def test_delete_completed_tie_preserves_result(self):
        self.complete_tie()

        self.assert_tie_detachment()

        self.assertEqual(
            self.fixture.status,
            "FINISHED",
        )

        self.assertEqual(self.fixture.home_score, 3)
        self.assertEqual(self.fixture.away_score, 1)

    def test_delete_two_legged_tie_detaches_both_fixtures(self):
        self.enable_two_legged_format()

        second_leg = self.assert_valid_creation(
            self.second_leg_payload()
        )

        self.assert_tie_detachment()

        second_leg.refresh_from_db()

        self.assertIsNone(
            second_leg.knockout_tie_id
        )

        self.assertEqual(second_leg.leg, 2)

    def test_delete_round_cascades_ties_and_detaches_fixtures(self):
        from competitions.models import KnockoutTie

        another_tie = KnockoutTie.objects.create(
            knockout_round=self.round,
            home_club=self.real_madrid,
            away_club=self.barcelona,
        )

        Match.objects.create(
            season=self.season,
            knockout_tie=another_tie,
            home_club=self.real_madrid,
            away_club=self.barcelona,
            kickoff=self.fixture.kickoff,
            status="SCHEDULED",
            leg=1,
        )

        round_id = self.round.pk

        expected_state = self.database_snapshot()

        tie_ids = {
            record["id"]
            for record in expected_state["ties"]
            if record["knockout_round_id"] == round_id
        }

        expected_state["rounds"] = [
            record
            for record in expected_state["rounds"]
            if record["id"] != round_id
        ]

        expected_state["ties"] = [
            record
            for record in expected_state["ties"]
            if record["id"] not in tie_ids
        ]

        for record in expected_state["fixtures"]:
            if record["knockout_tie_id"] in tie_ids:
                record["knockout_tie_id"] = None

        self.round.delete()

        self.assertEqual(
            self.database_snapshot(),
            expected_state,
        )

    def test_delete_unrelated_round_preserves_fixture(self):
        from competitions.models import KnockoutRound

        unrelated_round = KnockoutRound.objects.create(
            season=self.season,
            name="QUARTER_FINAL",
            order=2,
            tie_format="SINGLE_LEG",
        )

        round_id = unrelated_round.pk

        expected_state = self.database_snapshot()

        expected_state["rounds"] = [
            record
            for record in expected_state["rounds"]
            if record["id"] != round_id
        ]

        unrelated_round.delete()

        self.assertEqual(
            self.database_snapshot(),
            expected_state,
        )

    def test_delete_fixture_through_orm_preserves_tie(self):
        fixture_id = self.fixture.pk

        expected_state = self.database_snapshot()

        expected_state["fixtures"] = [
            record
            for record in expected_state["fixtures"]
            if record["id"] != fixture_id
        ]

        self.fixture.delete()

        self.assertEqual(
            self.database_snapshot(),
            expected_state,
        )

        self.tie.refresh_from_db()

        self.assertFalse(self.tie.is_completed)
        self.assertIsNone(self.tie.winner_id)

    def test_delete_knockout_home_club_is_protected(self):
        self.assert_protected_club_deletion(
            self.barcelona
        )

    def test_delete_knockout_away_club_is_protected(self):
        self.assert_protected_club_deletion(
            self.real_madrid
        )

    def test_delete_completed_tie_winner_is_protected(self):
        self.complete_tie()

        self.assert_protected_club_deletion(
            self.barcelona
        )

    def test_retrieve_detached_knockout_fixture(self):
        self.assert_tie_detachment()

        response = self.client.get(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["id"],
            self.fixture.pk,
        )

        self.assertIsNone(
            response.data["knockout_tie"]
        )

        self.assertEqual(
            response.data["leg"],
            1,
        )

    def test_update_detached_fixture_with_retained_leg(self):
        self.assert_tie_detachment()

        original_state = self.database_snapshot()

        response = self.client.patch(
            self.detail_url,
            {"matchweek": 2},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn(
            "leg",
            response.data,
        )

        self.assertEqual(
            self.database_snapshot(),
            original_state,
        )

    def test_orm_delete_completed_fixture_preserves_completed_tie(self):
        self.complete_tie()

        fixture_id = self.fixture.pk

        expected_state = self.database_snapshot()

        expected_state["fixtures"] = [
            record
            for record in expected_state["fixtures"]
            if record["id"] != fixture_id
        ]

        self.fixture.delete()

        self.assertEqual(
            self.database_snapshot(),
            expected_state,
        )

        self.tie.refresh_from_db()

        self.assertTrue(
            self.tie.is_completed
        )

        self.assertEqual(
            self.tie.winner_id,
            self.barcelona.pk,
        )

        self.assertFalse(
            self.tie.matches.exists()
        )


class FixtureCrossApplicationDeletionTests(TestCase):

    def setUp(self):
        FixtureAPITests.setUp(self)

    def finish_regular_fixture(self):
        self.fixture.status = "FINISHED"
        self.fixture.home_score = 3
        self.fixture.away_score = 1

        self.fixture.save(
            update_fields=[
                "status",
                "home_score",
                "away_score",
            ]
        )

    def assert_league_cascade(self, use_api=False):
        league_id = self.league.pk

        club_ids = list(
            Club.objects.filter(
                league_id=league_id
            ).values_list("pk", flat=True)
        )

        fixture_id = self.fixture.pk
        season_id = self.season.pk
        competition_id = self.competition.pk

        if use_api:
            response = self.client.delete(
                reverse(
                    "league-detail",
                    args=[league_id],
                )
            )

            self.assertEqual(
                response.status_code,
                status.HTTP_204_NO_CONTENT,
            )
        else:
            self.league.delete()

        self.assertFalse(
            League.objects.filter(
                pk=league_id
            ).exists()
        )

        self.assertFalse(
            Club.objects.filter(
                pk__in=club_ids
            ).exists()
        )

        self.assertFalse(
            Match.objects.filter(
                pk=fixture_id
            ).exists()
        )

        self.assertFalse(
            CompetitionEntry.objects.filter(
                club_id__in=club_ids
            ).exists()
        )

        self.assertTrue(
            Season.objects.filter(
                pk=season_id
            ).exists()
        )

        self.assertTrue(
            Competition.objects.filter(
                pk=competition_id
            ).exists()
        )

    def standings(self):
        from competitions.standings import (
            calculate_standings,
        )

        return calculate_standings(
            self.season
        )

    def total_standings_points(self):
        return sum(
            row["points"]
            for row in self.standings()
        )

    def test_league_deletion_cascades_fixtures(self):
        self.assert_league_cascade()

    def test_league_deletion_cascades_finished_results(self):
        self.finish_regular_fixture()

        self.assert_league_cascade()

    def test_api_league_deletion_cascades_fixtures(self):
        self.assert_league_cascade(
            use_api=True
        )

    def test_club_deletion_removes_standings_result(self):
        self.finish_regular_fixture()

        self.assertEqual(
            self.total_standings_points(),
            3,
        )

        self.liverpool.delete()

        self.assertEqual(
            self.total_standings_points(),
            0,
        )

        self.assertEqual(
            len(self.standings()),
            2,
        )

    def test_fixture_deletion_removes_standings_points(self):
        self.finish_regular_fixture()

        self.assertEqual(
            self.total_standings_points(),
            3,
        )

        self.fixture.delete()

        self.assertEqual(
            self.total_standings_points(),
            0,
        )

        self.assertEqual(
            len(self.standings()),
            3,
        )

    def test_season_detachment_removes_standings_result(self):
        self.finish_regular_fixture()

        self.assertEqual(
            self.total_standings_points(),
            3,
        )

        self.fixture.season = None

        self.fixture.save(
            update_fields=["season"]
        )

        self.assertEqual(
            self.total_standings_points(),
            0,
        )

        self.assertTrue(
            Match.objects.filter(
                pk=self.fixture.pk
            ).exists()
        )


class FixtureKnockoutCrossApplicationTests(TestCase):

    def setUp(self):
        FixtureKnockoutRelationshipTests.setUp(self)

    def knockout_snapshot(self):
        return KnockoutFixtureCreationTests.knockout_snapshot(
            self
        )

    def fixture_snapshot(self):
        return KnockoutFixtureCreationTests.fixture_snapshot(
            self
        )

    def assert_valid_creation(self, payload):
        return KnockoutFixtureCreationTests.assert_valid_creation(
            self,
            payload,
        )

    def complete_tie(self):
        FixtureKnockoutRelationshipTests.complete_tie(
            self
        )

    def database_snapshot(self):
        return FixtureKnockoutRelationshipTests.database_snapshot(
            self
        )

    def total_standings_points(self):
        from competitions.standings import (
            calculate_standings,
        )

        return sum(
            row["points"]
            for row in calculate_standings(
                self.season
            )
        )

    def test_league_with_knockout_participants_is_protected(self):
        from django.db import transaction
        from django.db.models.deletion import ProtectedError

        original_state = self.database_snapshot()
        league_id = self.league.pk

        with self.assertRaises(ProtectedError):
            with transaction.atomic():
                self.league.delete()

        self.assertTrue(
            League.objects.filter(
                pk=league_id
            ).exists()
        )

        self.assertEqual(
            self.database_snapshot(),
            original_state,
        )

    def test_completed_knockout_fixture_excluded_from_standings(self):
        self.complete_tie()

        self.assertEqual(
            self.total_standings_points(),
            0,
        )

    def test_deleted_tie_causes_standings_contamination(self):
        self.complete_tie()

        self.assertEqual(
            self.total_standings_points(),
            0,
        )

        self.tie.delete()

        self.fixture.refresh_from_db()

        self.assertIsNone(
            self.fixture.knockout_tie_id
        )

        self.assertEqual(
            self.fixture.leg,
            1,
        )

        self.assertEqual(
            self.total_standings_points(),
            3,
        )

    def test_deleted_round_causes_standings_contamination(self):
        self.complete_tie()

        self.assertEqual(
            self.total_standings_points(),
            0,
        )

        self.round.delete()

        self.fixture.refresh_from_db()

        self.assertIsNone(
            self.fixture.knockout_tie_id
        )

        self.assertEqual(
            self.total_standings_points(),
            3,
        )


class FixtureDatabaseConstraintTests(TestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

    def fixture_snapshot(self):
        return list(
            Match.objects.order_by("pk").values()
        )

    def create_knockout_fixture(self, **overrides):
        fields = {
            "league": None,
            "season": self.season,
            "knockout_tie": self.tie,
            "home_club": self.barcelona,
            "away_club": self.real_madrid,
            "kickoff": timezone.now(),
            "status": "SCHEDULED",
            "leg": 1,
        }

        fields.update(overrides)

        return Match.objects.create(**fields)

    def create_regular_fixture(self, **overrides):
        fields = {
            "league": self.league,
            "season": self.season,
            "home_club": self.barcelona,
            "away_club": self.real_madrid,
            "kickoff": timezone.now(),
            "status": "SCHEDULED",
        }

        fields.update(overrides)

        return Match.objects.create(**fields)

    def assert_constraint_rejection(
        self,
        operation,
        expected_constraint,
    ):
        from django.db import IntegrityError, transaction

        original_state = self.fixture_snapshot()

        with self.assertRaises(IntegrityError) as context:
            with transaction.atomic():
                operation()

        cause = context.exception.__cause__
        diagnostic = getattr(cause, "diag", None)

        self.assertEqual(
            getattr(diagnostic, "constraint_name", None),
            expected_constraint,
        )

        self.assertEqual(
            self.fixture_snapshot(),
            original_state,
        )

    def enable_two_legged_format(self):
        self.round.tie_format = "TWO_LEGGED"

        self.round.save(
            update_fields=["tie_format"]
        )

    def create_second_leg(self):
        return self.create_knockout_fixture(
            leg=2,
            home_club=self.real_madrid,
            away_club=self.barcelona,
        )

    def test_duplicate_leg_constraint_diagnostic(self):
        self.create_knockout_fixture()

        self.assert_constraint_rejection(
            lambda: self.create_knockout_fixture(),
            "unique_knockout_tie_leg",
        )

    def test_missing_leg_constraint_diagnostic(self):
        self.assert_constraint_rejection(
            lambda: self.create_knockout_fixture(
                leg=None
            ),
            "valid_knockout_fixture_leg",
        )

    def test_invalid_leg_constraint_diagnostic(self):
        self.assert_constraint_rejection(
            lambda: self.create_knockout_fixture(
                leg=3
            ),
            "valid_knockout_fixture_leg",
        )

    def test_database_rejects_duplicate_leg_update(self):
        self.enable_two_legged_format()

        self.create_knockout_fixture()
        second_leg = self.create_second_leg()

        self.assert_constraint_rejection(
            lambda: Match.objects.filter(
                pk=second_leg.pk
            ).update(leg=1),
            "unique_knockout_tie_leg",
        )

    def test_database_rejects_missing_leg_update(self):
        fixture = self.create_knockout_fixture()

        self.assert_constraint_rejection(
            lambda: Match.objects.filter(
                pk=fixture.pk
            ).update(leg=None),
            "valid_knockout_fixture_leg",
        )

    def test_database_rejects_invalid_leg_update(self):
        fixture = self.create_knockout_fixture()

        self.assert_constraint_rejection(
            lambda: Match.objects.filter(
                pk=fixture.pk
            ).update(leg=3),
            "valid_knockout_fixture_leg",
        )

    def test_same_leg_allowed_across_different_ties(self):
        from competitions.models import KnockoutTie

        first = self.create_knockout_fixture()

        another_tie = KnockoutTie.objects.create(
            knockout_round=self.round,
            home_club=self.real_madrid,
            away_club=self.barcelona,
        )

        second = self.create_knockout_fixture(
            knockout_tie=another_tie,
            home_club=self.real_madrid,
            away_club=self.barcelona,
        )

        self.assertNotEqual(first.pk, second.pk)

        self.assertEqual(first.leg, 1)
        self.assertEqual(second.leg, 1)

        self.assertNotEqual(
            first.knockout_tie_id,
            second.knockout_tie_id,
        )

        self.assertEqual(Match.objects.count(), 2)

    def test_both_valid_legs_allowed_for_same_tie(self):
        self.enable_two_legged_format()

        first = self.create_knockout_fixture()
        second = self.create_second_leg()

        self.assertNotEqual(first.pk, second.pk)

        self.assertEqual(
            first.knockout_tie_id,
            second.knockout_tie_id,
        )

        self.assertEqual(
            set(
                Match.objects.filter(
                    knockout_tie=self.tie
                ).values_list("leg", flat=True)
            ),
            {1, 2},
        )

        self.assertEqual(Match.objects.count(), 2)

    def test_database_rejects_negative_home_score(self):
        self.assert_constraint_rejection(
            lambda: self.create_regular_fixture(
                home_score=-1
            ),
            "fixtures_match_home_score_check",
        )

    def test_database_rejects_negative_away_score(self):
        self.assert_constraint_rejection(
            lambda: self.create_regular_fixture(
                away_score=-1
            ),
            "fixtures_match_away_score_check",
        )

    def test_database_rejects_negative_home_penalties(self):
        self.assert_constraint_rejection(
            lambda: self.create_regular_fixture(
                home_penalties=-1
            ),
            "fixtures_match_home_penalties_check",
        )

    def test_database_rejects_negative_away_penalties(self):
        self.assert_constraint_rejection(
            lambda: self.create_regular_fixture(
                away_penalties=-1
            ),
            "fixtures_match_away_penalties_check",
        )

    def test_database_rejects_negative_matchweek(self):
        self.assert_constraint_rejection(
            lambda: self.create_regular_fixture(
                matchweek=-1
            ),
            "fixtures_match_matchweek_check",
        )

    def test_database_rejects_negative_regular_fixture_leg(self):
        self.assert_constraint_rejection(
            lambda: self.create_regular_fixture(
                leg=-1
            ),
            "fixtures_match_leg_check",
        )




class FixtureIntegrityErrorAPITests(TestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

    def fixture_snapshot(self):
        return list(
            Match.objects.order_by("pk").values()
        )

    def knockout_snapshot(self):
        return KnockoutFixtureCreationTests.knockout_snapshot(
            self
        )

    def assert_valid_creation(self, payload):
        return KnockoutFixtureCreationTests.assert_valid_creation(
            self,
            payload,
        )

    def database_snapshot(self):
        return {
            "fixtures": self.fixture_snapshot(),
            "ties": self.knockout_snapshot(),
        }

    def create_existing_fixture(self):
        return self.assert_valid_creation(
            self.payload.copy()
        )

    def create_database_error(self, constraint_name):
        from django.db import IntegrityError
        from types import SimpleNamespace

        cause = Exception("Simulated PostgreSQL error")

        cause.diag = SimpleNamespace(
            constraint_name=constraint_name
        )

        error = IntegrityError(
            "Simulated database constraint violation"
        )

        error.__cause__ = cause

        return error

    def assert_api_integrity_error(
        self,
        method,
        constraint_name,
        expected_message,
    ):
        from unittest.mock import patch
        from fixtures.serializers import MatchSerializer

        if method == "post":
            url = self.list_url
            payload = self.payload.copy()

        else:
            fixture = self.create_existing_fixture()

            url = reverse(
                "fixture-detail",
                args=[fixture.pk],
            )

            if method == "patch":
                payload = {"matchweek": 2}

            else:
                payload = {
                    **self.payload,
                    "matchweek": 2,
                }

        original_state = self.database_snapshot()

        error = self.create_database_error(
            constraint_name
        )

        with patch.object(
            MatchSerializer,
            "save",
            side_effect=error,
        ) as mocked_save:

            response = getattr(
                self.client,
                method,
            )(
                url,
                payload,
                format="json",
            )

            mocked_save.assert_called_once()

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("leg", response.data)

        self.assertEqual(
            str(response.data["leg"]),
            expected_message,
        )

        self.assertEqual(
            self.database_snapshot(),
            original_state,
        )

    def test_post_duplicate_leg_integrity_error(self):
        self.assert_api_integrity_error(
            "post",
            "unique_knockout_tie_leg",
            "A fixture already exists for this knockout tie and leg.",
        )

    def test_post_invalid_leg_integrity_error(self):
        self.assert_api_integrity_error(
            "post",
            "valid_knockout_fixture_leg",
            "Invalid knockout fixture leg.",
        )

    def test_patch_duplicate_leg_integrity_error(self):
        self.assert_api_integrity_error(
            "patch",
            "unique_knockout_tie_leg",
            "A fixture already exists for this knockout tie and leg.",
        )

    def test_patch_invalid_leg_integrity_error(self):
        self.assert_api_integrity_error(
            "patch",
            "valid_knockout_fixture_leg",
            "Invalid knockout fixture leg.",
        )

    def test_put_duplicate_leg_integrity_error(self):
        self.assert_api_integrity_error(
            "put",
            "unique_knockout_tie_leg",
            "A fixture already exists for this knockout tie and leg.",
        )

    def test_put_invalid_leg_integrity_error(self):
        self.assert_api_integrity_error(
            "put",
            "valid_knockout_fixture_leg",
            "Invalid knockout fixture leg.",
        )

    def assert_unexpected_error_propagated(self, error):
        from django.db import IntegrityError
        from fixtures.views import MatchViewSet

        original_state = self.database_snapshot()

        with self.assertRaises(IntegrityError) as context:
            MatchViewSet()._handle_integrity_error(
                error
            )

        self.assertIs(
            context.exception,
            error,
        )

        self.assertEqual(
            self.database_snapshot(),
            original_state,
        )

    def test_unknown_constraint_is_reraised(self):
        error = self.create_database_error(
            "unexpected_fixture_constraint"
        )

        self.assert_unexpected_error_propagated(
            error
        )

    def test_missing_diagnostic_is_reraised(self):
        from django.db import IntegrityError

        error = IntegrityError(
            "Unexpected database error"
        )

        self.assert_unexpected_error_propagated(
            error
        )

    def test_missing_constraint_name_is_reraised(self):
        error = self.create_database_error(None)

        self.assert_unexpected_error_propagated(
            error
        )

    def test_creation_succeeds_after_integrity_error(self):
        from unittest.mock import patch
        from fixtures.serializers import MatchSerializer

        original_state = self.database_snapshot()

        error = self.create_database_error(
            "unique_knockout_tie_leg"
        )

        with patch.object(
            MatchSerializer,
            "save",
            side_effect=error,
        ):
            response = self.client.post(
                self.list_url,
                self.payload.copy(),
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            self.database_snapshot(),
            original_state,
        )

        fixture = self.assert_valid_creation(
            self.payload.copy()
        )

        self.assertTrue(
            Match.objects.filter(
                pk=fixture.pk
            ).exists()
        )

        self.assertEqual(Match.objects.count(), 1)

    def test_update_succeeds_after_integrity_error(self):
        from unittest.mock import patch
        from fixtures.serializers import MatchSerializer

        fixture = self.create_existing_fixture()

        url = reverse(
            "fixture-detail",
            args=[fixture.pk],
        )

        original_state = self.database_snapshot()

        error = self.create_database_error(
            "valid_knockout_fixture_leg"
        )

        with patch.object(
            MatchSerializer,
            "save",
            side_effect=error,
        ):
            response = self.client.patch(
                url,
                {"matchweek": 2},
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            self.database_snapshot(),
            original_state,
        )

        response = self.client.patch(
            url,
            {"matchweek": 3},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        fixture.refresh_from_db()

        self.assertEqual(fixture.matchweek, 3)

        expected_state = original_state
        expected_state["fixtures"][0]["matchweek"] = 3

        self.assertEqual(
            self.database_snapshot(),
            expected_state,
        )


class FixtureTransactionRollbackTests(TestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

    def fixture_snapshot(self):
        return KnockoutFixtureCreationTests.fixture_snapshot(
            self
        )

    def knockout_snapshot(self):
        return KnockoutFixtureCreationTests.knockout_snapshot(
            self
        )

    def assert_valid_creation(self, payload):
        return KnockoutFixtureCreationTests.assert_valid_creation(
            self,
            payload,
        )

    def database_snapshot(self):
        return {
            "fixtures": self.fixture_snapshot(),
            "ties": self.knockout_snapshot(),
        }

    def finished_payload(self):
        return {
            **self.payload,
            "status": "FINISHED",
            "home_score": 3,
            "away_score": 1,
        }

    def simulate_processing_failure(
        self,
        method,
        url,
        payload,
        change_tie=False,
    ):
        from unittest.mock import patch
        from fixtures.serializers import MatchSerializer
        from competitions.models import KnockoutTie

        original_state = self.database_snapshot()
        original_save = MatchSerializer.save

        observed = {}

        def save_then_fail(serializer, *args, **kwargs):
            fixture = original_save(
                serializer,
                *args,
                **kwargs,
            )

            observed["fixture_id"] = fixture.pk

            saved_fixture = Match.objects.get(
                pk=fixture.pk
            )

            self.assertEqual(
                saved_fixture.status,
                "FINISHED",
            )

            self.assertEqual(
                saved_fixture.home_score,
                3,
            )

            self.assertEqual(
                saved_fixture.away_score,
                1,
            )

            if change_tie:
                KnockoutTie.objects.filter(
                    pk=self.tie.pk
                ).update(
                    is_completed=True,
                    winner_id=self.barcelona.pk,
                )

                changed_tie = KnockoutTie.objects.get(
                    pk=self.tie.pk
                )

                self.assertTrue(
                    changed_tie.is_completed
                )

                self.assertEqual(
                    changed_tie.winner_id,
                    self.barcelona.pk,
                )

            raise RuntimeError(
                "Simulated failure after database write"
            )

        with patch.object(
            MatchSerializer,
            "save",
            new=save_then_fail,
        ):
            with self.assertRaisesMessage(
                RuntimeError,
                "Simulated failure after database write",
            ):
                getattr(self.client, method)(
                    url,
                    payload,
                    format="json",
                )

        self.assertIn(
            "fixture_id",
            observed,
        )

        self.assertEqual(
            self.database_snapshot(),
            original_state,
        )

        return observed["fixture_id"]

    def test_fixture_creation_rolls_back_after_write(self):
        fixture_id = self.simulate_processing_failure(
            "post",
            self.list_url,
            self.finished_payload(),
        )

        self.assertFalse(
            Match.objects.filter(
                pk=fixture_id
            ).exists()
        )

        self.assertEqual(
            Match.objects.count(),
            0,
        )

    def test_patch_result_rolls_back_after_write(self):
        fixture = self.assert_valid_creation(
            self.payload.copy()
        )

        url = reverse(
            "fixture-detail",
            args=[fixture.pk],
        )

        self.simulate_processing_failure(
            "patch",
            url,
            {
                "status": "FINISHED",
                "home_score": 3,
                "away_score": 1,
            },
        )

        fixture.refresh_from_db()

        self.assertEqual(
            fixture.status,
            "SCHEDULED",
        )

        self.assertIsNone(fixture.home_score)
        self.assertIsNone(fixture.away_score)

    def test_put_result_rolls_back_after_write(self):
        fixture = self.assert_valid_creation(
            self.payload.copy()
        )

        url = reverse(
            "fixture-detail",
            args=[fixture.pk],
        )

        self.simulate_processing_failure(
            "put",
            url,
            self.finished_payload(),
        )

        fixture.refresh_from_db()

        self.assertEqual(
            fixture.status,
            "SCHEDULED",
        )

        self.assertIsNone(fixture.home_score)
        self.assertIsNone(fixture.away_score)

    def test_fixture_and_tie_changes_roll_back_together(self):
        fixture = self.assert_valid_creation(
            self.payload.copy()
        )

        url = reverse(
            "fixture-detail",
            args=[fixture.pk],
        )

        self.simulate_processing_failure(
            "patch",
            url,
            {
                "status": "FINISHED",
                "home_score": 3,
                "away_score": 1,
            },
            change_tie=True,
        )

        fixture.refresh_from_db()
        self.tie.refresh_from_db()

        self.assertEqual(
            fixture.status,
            "SCHEDULED",
        )

        self.assertIsNone(fixture.home_score)
        self.assertIsNone(fixture.away_score)

        self.assertFalse(self.tie.is_completed)
        self.assertIsNone(self.tie.winner_id)

    def test_rollback_preserves_unrelated_fixtures(self):
        unrelated = Match.objects.create(
            league=self.league,
            season=self.season,
            home_club=self.real_madrid,
            away_club=self.barcelona,
            kickoff=timezone.now(),
            status="FINISHED",
            home_score=2,
            away_score=2,
        )

        original_unrelated = Match.objects.filter(
            pk=unrelated.pk
        ).values().get()

        self.simulate_processing_failure(
            "post",
            self.list_url,
            self.finished_payload(),
            change_tie=True,
        )

        self.assertEqual(
            Match.objects.filter(
                pk=unrelated.pk
            ).values().get(),
            original_unrelated,
        )

        self.assertEqual(
            Match.objects.count(),
            1,
        )

    def test_creation_succeeds_after_rollback(self):
        self.simulate_processing_failure(
            "post",
            self.list_url,
            self.finished_payload(),
            change_tie=True,
        )

        response = self.client.post(
            self.list_url,
            self.finished_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        fixture = Match.objects.get(
            pk=response.data["id"]
        )

        self.tie.refresh_from_db()

        self.assertEqual(
            fixture.status,
            "FINISHED",
        )

        self.assertEqual(fixture.home_score, 3)
        self.assertEqual(fixture.away_score, 1)

        self.assertTrue(self.tie.is_completed)

        self.assertEqual(
            self.tie.winner_id,
            self.barcelona.pk,
        )

        self.assertEqual(
            Match.objects.count(),
            1,
        )

    def test_result_submission_succeeds_after_rollback(self):
        fixture = self.assert_valid_creation(
            self.payload.copy()
        )

        url = reverse(
            "fixture-detail",
            args=[fixture.pk],
        )

        payload = {
            "status": "FINISHED",
            "home_score": 3,
            "away_score": 1,
        }

        self.simulate_processing_failure(
            "patch",
            url,
            payload,
            change_tie=True,
        )

        response = self.client.patch(
            url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        fixture.refresh_from_db()
        self.tie.refresh_from_db()

        self.assertEqual(
            fixture.status,
            "FINISHED",
        )

        self.assertEqual(fixture.home_score, 3)
        self.assertEqual(fixture.away_score, 1)

        self.assertTrue(self.tie.is_completed)

        self.assertEqual(
            self.tie.winner_id,
            self.barcelona.pk,
        )

        self.assertEqual(
            Match.objects.count(),
            1,
        )


from django.test import TransactionTestCase






class FixtureConcurrentCreationTests(TransactionTestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

    def enable_two_legged_format(self):
        self.round.tie_format = "TWO_LEGGED"

        self.round.save(
            update_fields=["tie_format"]
        )

    def second_leg_payload(self):
        return KnockoutFixtureCreationTests.second_leg_payload(
            self
        )

    def concurrent_create(self, first_payload, second_payload):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import connections
        from unittest.mock import patch
        from fixtures.views import MatchViewSet

        barrier = Barrier(2)

        original_create = MatchViewSet.perform_create

        def synchronized_create(view, serializer):
            barrier.wait(timeout=10)

            return original_create(
                view,
                serializer,
            )

        def create_fixture(payload):
            try:
                response = staff_api_client(user=self.staff_user).post(
                    self.list_url,
                    payload.copy(),
                    format="json",
                )

                return (
                    response.status_code,
                    response.data,
                )

            finally:
                connections.close_all()

        with patch.object(
            MatchViewSet,
            "perform_create",
            synchronized_create,
        ):
            with ThreadPoolExecutor(
                max_workers=2
            ) as executor:

                first = executor.submit(
                    create_fixture,
                    first_payload,
                )

                second = executor.submit(
                    create_fixture,
                    second_payload,
                )

                return [
                    first.result(timeout=30),
                    second.result(timeout=30),
                ]

    def assert_active_tie(self):
        self.tie.refresh_from_db()

        self.assertFalse(self.tie.is_completed)
        self.assertIsNone(self.tie.winner_id)

    def test_concurrent_first_and_second_leg_creation(self):
        self.enable_two_legged_format()

        results = self.concurrent_create(
            self.payload,
            self.second_leg_payload(),
        )

        self.assertCountEqual(
            [result[0] for result in results],
            [201, 201],
        )

        fixtures = Match.objects.filter(
            knockout_tie=self.tie
        )

        self.assertEqual(fixtures.count(), 2)

        self.assertEqual(
            set(
                fixtures.values_list(
                    "leg",
                    flat=True,
                )
            ),
            {1, 2},
        )

        first = fixtures.get(leg=1)
        second = fixtures.get(leg=2)

        self.assertEqual(
            first.home_club_id,
            self.barcelona.pk,
        )

        self.assertEqual(
            second.home_club_id,
            self.real_madrid.pk,
        )

        self.assert_active_tie()

    def test_concurrent_duplicate_second_leg_creation(self):
        self.enable_two_legged_format()

        response = self.client.post(
            self.list_url,
            self.payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        first_leg = Match.objects.filter(
            pk=response.data["id"]
        ).values().get()

        payload = self.second_leg_payload()

        results = self.concurrent_create(
            payload,
            payload,
        )

        self.assertCountEqual(
            [result[0] for result in results],
            [201, 400],
        )

        rejected = next(
            result[1]
            for result in results
            if result[0] == 400
        )

        self.assertIn("leg", rejected)

        self.assertEqual(
            Match.objects.filter(
                knockout_tie=self.tie,
                leg=2,
            ).count(),
            1,
        )

        self.assertEqual(
            Match.objects.filter(
                pk=first_leg["id"]
            ).values().get(),
            first_leg,
        )

        self.assertEqual(Match.objects.count(), 2)

        self.assert_active_tie()

    def test_concurrent_creation_across_different_ties(self):
        from competitions.models import KnockoutTie

        another_tie = KnockoutTie.objects.create(
            knockout_round=self.round,
            home_club=self.real_madrid,
            away_club=self.barcelona,
        )

        second_payload = {
            **self.payload,
            "knockout_tie": another_tie.pk,
            "home_club": self.real_madrid.pk,
            "away_club": self.barcelona.pk,
        }

        results = self.concurrent_create(
            self.payload,
            second_payload,
        )

        self.assertCountEqual(
            [result[0] for result in results],
            [201, 201],
        )

        self.assertEqual(
            Match.objects.filter(
                knockout_tie=self.tie,
                leg=1,
            ).count(),
            1,
        )

        self.assertEqual(
            Match.objects.filter(
                knockout_tie=another_tie,
                leg=1,
            ).count(),
            1,
        )

        self.assertEqual(Match.objects.count(), 2)

        self.assert_active_tie()

        another_tie.refresh_from_db()

        self.assertFalse(
            another_tie.is_completed
        )

        self.assertIsNone(
            another_tie.winner_id
        )

    def test_concurrent_finished_fixture_creation(self):
        first_payload = {
            **self.payload,
            "status": "FINISHED",
            "home_score": 3,
            "away_score": 1,
        }

        second_payload = {
            **self.payload,
            "status": "FINISHED",
            "home_score": 0,
            "away_score": 2,
        }

        results = self.concurrent_create(
            first_payload,
            second_payload,
        )

        self.assertCountEqual(
            [result[0] for result in results],
            [201, 400],
        )

        self.assertEqual(
            Match.objects.filter(
                knockout_tie=self.tie
            ).count(),
            1,
        )

        accepted = next(
            result[1]
            for result in results
            if result[0] == 201
        )

        fixture = Match.objects.get(
            pk=accepted["id"]
        )

        self.tie.refresh_from_db()

        self.assertEqual(
            fixture.status,
            "FINISHED",
        )

        self.assertEqual(
            fixture.home_score,
            accepted["home_score"],
        )

        self.assertEqual(
            fixture.away_score,
            accepted["away_score"],
        )

        expected_winner = (
            self.barcelona.pk
            if fixture.home_score > fixture.away_score
            else self.real_madrid.pk
        )

        self.assertTrue(self.tie.is_completed)

        self.assertEqual(
            self.tie.winner_id,
            expected_winner,
        )

    def test_concurrent_regular_fixture_creation(self):
        first_payload = {
            **self.payload,
            "league": self.league.pk,
            "knockout_tie": None,
            "leg": None,
            "matchweek": 1,
        }

        second_payload = {
            **first_payload,
            "home_club": self.real_madrid.pk,
            "away_club": self.barcelona.pk,
            "matchweek": 2,
            "kickoff": "2027-03-10T20:00:00Z",
        }

        results = self.concurrent_create(
            first_payload,
            second_payload,
        )

        self.assertCountEqual(
            [result[0] for result in results],
            [201, 201],
        )

        fixtures = Match.objects.filter(
            knockout_tie__isnull=True
        )

        self.assertEqual(fixtures.count(), 2)

        self.assertEqual(
            set(
                fixtures.values_list(
                    "matchweek",
                    flat=True,
                )
            ),
            {1, 2},
        )

        self.assertEqual(Match.objects.count(), 2)

        self.assert_active_tie()


class FixtureConcurrentUpdateTests(TransactionTestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

    def create_fixture(self, payload):
        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        return Match.objects.get(
            pk=response.data["id"]
        )

    def create_regular_fixture(self):
        return self.create_fixture({
            **self.payload,
            "league": self.league.pk,
            "knockout_tie": None,
            "leg": None,
            "matchweek": 1,
        })

    def create_two_legged_fixtures(self):
        self.round.tie_format = "TWO_LEGGED"

        self.round.save(
            update_fields=["tie_format"]
        )

        first = self.create_fixture(
            self.payload.copy()
        )

        second = self.create_fixture(
            KnockoutFixtureCreationTests.second_leg_payload(
                self
            )
        )

        return first, second

    def fixture_url(self, fixture):
        return reverse(
            "fixture-detail",
            args=[fixture.pk],
        )

    def concurrent_update(
        self,
        first_fixture,
        first_payload,
        second_fixture,
        second_payload,
    ):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import connections
        from unittest.mock import patch
        from fixtures.views import MatchViewSet

        barrier = Barrier(2)

        original_update = MatchViewSet.perform_update

        def synchronized_update(view, serializer):
            barrier.wait(timeout=10)

            return original_update(
                view,
                serializer,
            )

        def update_fixture(url, payload):
            try:
                response = staff_api_client(user=self.staff_user).patch(
                    url,
                    payload.copy(),
                    format="json",
                )

                return (
                    response.status_code,
                    response.data,
                )

            finally:
                connections.close_all()

        with patch.object(
            MatchViewSet,
            "perform_update",
            synchronized_update,
        ):
            with ThreadPoolExecutor(
                max_workers=2
            ) as executor:

                first = executor.submit(
                    update_fixture,
                    self.fixture_url(first_fixture),
                    first_payload,
                )

                second = executor.submit(
                    update_fixture,
                    self.fixture_url(second_fixture),
                    second_payload,
                )

                return [
                    first.result(timeout=30),
                    second.result(timeout=30),
                ]

    def assert_successful_updates(self, results):
        self.assertEqual(
            [result[0] for result in results],
            [200, 200],
            results,
        )

    def assert_active_tie(self):
        self.tie.refresh_from_db()

        self.assertFalse(self.tie.is_completed)
        self.assertIsNone(self.tie.winner_id)

    def result_payload(self, home_score, away_score):
        return {
            "status": "FINISHED",
            "home_score": home_score,
            "away_score": away_score,
        }

    def assert_aggregate(
        self,
        home_aggregate,
        away_aggregate,
        matches_played,
    ):
        from competitions.knockout import calculate_aggregate

        aggregate = calculate_aggregate(
            self.tie
        )

        self.assertEqual(
            aggregate["home_aggregate"],
            home_aggregate,
        )

        self.assertEqual(
            aggregate["away_aggregate"],
            away_aggregate,
        )

        self.assertEqual(
            aggregate["matches_played"],
            matches_played,
        )

    def test_concurrent_regular_updates_preserve_both_fields(self):
        fixture = self.create_regular_fixture()

        original_count = Match.objects.count()

        new_kickoff = fixture.kickoff + timedelta(days=2)

        results = self.concurrent_update(
            fixture,
            {"matchweek": 5},
            fixture,
            {"kickoff": new_kickoff.isoformat()},
        )

        self.assert_successful_updates(results)

        fixture.refresh_from_db()

        self.assertEqual(fixture.matchweek, 5)

        self.assertEqual(
            fixture.kickoff,
            new_kickoff,
        )

        self.assertEqual(
            fixture.status,
            "SCHEDULED",
        )

        self.assertEqual(
            Match.objects.count(),
            original_count,
        )

        self.assert_active_tie()

    def test_concurrent_regular_results_remain_consistent(self):
        fixture = self.create_regular_fixture()

        results = self.concurrent_update(
            fixture,
            self.result_payload(3, 1),
            fixture,
            self.result_payload(0, 2),
        )

        self.assert_successful_updates(results)

        fixture.refresh_from_db()

        self.assertEqual(
            fixture.status,
            "FINISHED",
        )

        self.assertIn(
            (
                fixture.home_score,
                fixture.away_score,
            ),
            [(3, 1), (0, 2)],
        )

        self.assertEqual(
            Match.objects.count(),
            1,
        )

        self.assert_active_tie()

    def test_concurrent_knockout_scheduling_updates(self):
        fixture = self.create_fixture(
            self.payload.copy()
        )

        new_kickoff = fixture.kickoff + timedelta(days=3)

        results = self.concurrent_update(
            fixture,
            {"matchweek": 4},
            fixture,
            {"kickoff": new_kickoff.isoformat()},
        )

        self.assert_successful_updates(results)

        fixture.refresh_from_db()

        self.assertEqual(fixture.matchweek, 4)

        self.assertEqual(
            fixture.kickoff,
            new_kickoff,
        )

        self.assertEqual(
            fixture.knockout_tie_id,
            self.tie.pk,
        )

        self.assertEqual(fixture.leg, 1)

        self.assertEqual(
            fixture.status,
            "SCHEDULED",
        )

        self.assertEqual(Match.objects.count(), 1)

        self.assert_active_tie()

    def test_concurrent_two_legged_results_complete_tie(self):
        first, second = self.create_two_legged_fixtures()

        results = self.concurrent_update(
            first,
            self.result_payload(3, 0),
            second,
            self.result_payload(2, 1),
        )

        self.assert_successful_updates(results)

        first.refresh_from_db()
        second.refresh_from_db()
        self.tie.refresh_from_db()

        self.assertEqual(first.status, "FINISHED")
        self.assertEqual(second.status, "FINISHED")

        self.assertEqual(
            (first.home_score, first.away_score),
            (3, 0),
        )

        self.assertEqual(
            (second.home_score, second.away_score),
            (2, 1),
        )

        self.assert_aggregate(4, 2, 2)

        self.assertTrue(self.tie.is_completed)

        self.assertEqual(
            self.tie.winner_id,
            self.barcelona.pk,
        )

        self.assertEqual(Match.objects.count(), 2)

    def test_concurrent_two_legged_draw_keeps_tie_active(self):
        first, second = self.create_two_legged_fixtures()

        results = self.concurrent_update(
            first,
            self.result_payload(2, 0),
            second,
            self.result_payload(2, 0),
        )

        self.assert_successful_updates(results)

        first.refresh_from_db()
        second.refresh_from_db()

        self.assertEqual(first.status, "FINISHED")
        self.assertEqual(second.status, "FINISHED")

        self.assertEqual(
            (first.home_score, first.away_score),
            (2, 0),
        )

        self.assertEqual(
            (second.home_score, second.away_score),
            (2, 0),
        )

        self.assert_aggregate(2, 2, 2)

        self.assert_active_tie()

        self.assertEqual(Match.objects.count(), 2)

    def test_concurrent_results_across_independent_ties(self):
        from competitions.models import KnockoutTie

        first = self.create_fixture(
            self.payload.copy()
        )

        another_tie = KnockoutTie.objects.create(
            knockout_round=self.round,
            home_club=self.real_madrid,
            away_club=self.barcelona,
        )

        second = self.create_fixture({
            **self.payload,
            "knockout_tie": another_tie.pk,
            "home_club": self.real_madrid.pk,
            "away_club": self.barcelona.pk,
        })

        results = self.concurrent_update(
            first,
            self.result_payload(3, 1),
            second,
            self.result_payload(2, 0),
        )

        self.assert_successful_updates(results)

        first.refresh_from_db()
        second.refresh_from_db()

        self.tie.refresh_from_db()
        another_tie.refresh_from_db()

        self.assertEqual(first.status, "FINISHED")
        self.assertEqual(second.status, "FINISHED")

        self.assertEqual(
            (first.home_score, first.away_score),
            (3, 1),
        )

        self.assertEqual(
            (second.home_score, second.away_score),
            (2, 0),
        )

        self.assertTrue(self.tie.is_completed)
        self.assertTrue(another_tie.is_completed)

        self.assertEqual(
            self.tie.winner_id,
            self.barcelona.pk,
        )

        self.assertEqual(
            another_tie.winner_id,
            self.real_madrid.pk,
        )

        self.assertEqual(Match.objects.count(), 2)


class FixtureConcurrentDeletionTests(TransactionTestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

    def create_fixture(self, payload):
        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        return Match.objects.get(
            pk=response.data["id"]
        )

    def create_regular_fixture(self, **overrides):
        return self.create_fixture({
            **self.payload,
            "league": self.league.pk,
            "knockout_tie": None,
            "leg": None,
            "matchweek": 1,
            **overrides,
        })

    def fixture_url(self, fixture):
        return reverse(
            "fixture-detail",
            args=[fixture.pk],
        )

    def knockout_snapshot(self):
        return KnockoutFixtureCreationTests.knockout_snapshot(
            self
        )

    def concurrent_operations(
        self,
        first_operation,
        second_operation,
    ):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import connections
        from unittest.mock import patch
        from fixtures.views import MatchViewSet

        barrier = Barrier(2)

        original_update = MatchViewSet.perform_update
        original_destroy = MatchViewSet.perform_destroy

        def synchronized_update(view, serializer):
            barrier.wait(timeout=10)

            return original_update(
                view,
                serializer,
            )

        def synchronized_destroy(view, instance):
            barrier.wait(timeout=10)

            return original_destroy(
                view,
                instance,
            )

        def execute(operation):
            method, url, payload = operation

            try:
                client = staff_api_client(user=self.staff_user)

                if method == "delete":
                    response = client.delete(url)
                else:
                    response = client.patch(
                        url,
                        payload.copy(),
                        format="json",
                    )

                return (
                    response.status_code,
                    getattr(response, "data", None),
                )

            finally:
                connections.close_all()

        with patch.object(
            MatchViewSet,
            "perform_update",
            synchronized_update,
        ), patch.object(
            MatchViewSet,
            "perform_destroy",
            synchronized_destroy,
        ):
            with ThreadPoolExecutor(
                max_workers=2
            ) as executor:

                first = executor.submit(
                    execute,
                    first_operation,
                )

                second = executor.submit(
                    execute,
                    second_operation,
                )

                return [
                    first.result(timeout=30),
                    second.result(timeout=30),
                ]

    def assert_fixture_deleted(self, fixture):
        self.assertFalse(
            Match.objects.filter(
                pk=fixture.pk
            ).exists()
        )

        response = self.client.get(
            self.fixture_url(fixture)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def assert_active_tie(self):
        self.tie.refresh_from_db()

        self.assertFalse(self.tie.is_completed)
        self.assertIsNone(self.tie.winner_id)

    def test_concurrent_regular_fixture_deletion(self):
        fixture = self.create_regular_fixture()

        original_ties = self.knockout_snapshot()

        operation = (
            "delete",
            self.fixture_url(fixture),
            None,
        )

        results = self.concurrent_operations(
            operation,
            operation,
        )

        self.assertCountEqual(
            [result[0] for result in results],
            [204, 404],
        )

        self.assert_fixture_deleted(fixture)

        self.assertEqual(Match.objects.count(), 0)

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

    def test_concurrent_knockout_fixture_deletion(self):
        fixture = self.create_fixture(
            self.payload.copy()
        )

        original_ties = self.knockout_snapshot()

        operation = (
            "delete",
            self.fixture_url(fixture),
            None,
        )

        results = self.concurrent_operations(
            operation,
            operation,
        )

        self.assertCountEqual(
            [result[0] for result in results],
            [204, 404],
        )

        self.assert_fixture_deleted(fixture)

        self.assertEqual(Match.objects.count(), 0)

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

        self.assert_active_tie()

    def test_concurrent_regular_update_and_deletion(self):
        fixture = self.create_regular_fixture()

        unrelated = self.create_regular_fixture(
            matchweek=2,
            home_club=self.real_madrid.pk,
            away_club=self.barcelona.pk,
        )

        original_unrelated = Match.objects.filter(
            pk=unrelated.pk
        ).values().get()

        original_ties = self.knockout_snapshot()

        url = self.fixture_url(fixture)

        results = self.concurrent_operations(
            ("patch", url, {"matchweek": 5}),
            ("delete", url, None),
        )

        self.assertIn(
            results[0][0],
            [200, 404],
            results,
        )

        self.assertEqual(
            results[1][0],
            204,
            results,
        )

        self.assert_fixture_deleted(fixture)

        self.assertEqual(
            Match.objects.filter(
                pk=unrelated.pk
            ).values().get(),
            original_unrelated,
        )

        self.assertEqual(Match.objects.count(), 1)

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

    def test_concurrent_knockout_update_and_deletion(self):
        fixture = self.create_fixture(
            self.payload.copy()
        )

        original_ties = self.knockout_snapshot()

        url = self.fixture_url(fixture)

        results = self.concurrent_operations(
            ("patch", url, {"matchweek": 4}),
            ("delete", url, None),
        )

        self.assertIn(
            results[0][0],
            [200, 404],
            results,
        )

        self.assertEqual(
            results[1][0],
            204,
            results,
        )

        self.assert_fixture_deleted(fixture)

        self.assertEqual(Match.objects.count(), 0)

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

        self.assert_active_tie()

    def test_concurrent_deletion_of_both_knockout_legs(self):
        self.round.tie_format = "TWO_LEGGED"

        self.round.save(
            update_fields=["tie_format"]
        )

        first = self.create_fixture(
            self.payload.copy()
        )

        second = self.create_fixture(
            KnockoutFixtureCreationTests.second_leg_payload(
                self
            )
        )

        original_ties = self.knockout_snapshot()

        results = self.concurrent_operations(
            (
                "delete",
                self.fixture_url(first),
                None,
            ),
            (
                "delete",
                self.fixture_url(second),
                None,
            ),
        )

        self.assertEqual(
            [result[0] for result in results],
            [204, 204],
        )

        self.assert_fixture_deleted(first)
        self.assert_fixture_deleted(second)

        self.assertEqual(Match.objects.count(), 0)

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )

        self.assert_active_tie()

    def test_concurrent_independent_fixture_deletion(self):
        first = self.create_regular_fixture()

        second = self.create_regular_fixture(
            matchweek=2,
            home_club=self.real_madrid.pk,
            away_club=self.barcelona.pk,
        )

        original_ties = self.knockout_snapshot()

        results = self.concurrent_operations(
            (
                "delete",
                self.fixture_url(first),
                None,
            ),
            (
                "delete",
                self.fixture_url(second),
                None,
            ),
        )

        self.assertEqual(
            [result[0] for result in results],
            [204, 204],
        )

        self.assert_fixture_deleted(first)
        self.assert_fixture_deleted(second)

        self.assertEqual(Match.objects.count(), 0)

        self.assertEqual(
            self.knockout_snapshot(),
            original_ties,
        )


class FixtureKnockoutTieRaceTests(TransactionTestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

    def create_fixture(self):
        response = self.client.post(
            self.list_url,
            self.payload.copy(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        return Match.objects.get(
            pk=response.data["id"]
        )

    def fixture_snapshot(self):
        return list(
            Match.objects.order_by("pk").values()
        )

    def execute_after_tie_deletion(
        self,
        method,
        url,
        payload=None,
    ):
        from unittest.mock import patch
        from competitions.models import KnockoutTie
        from fixtures.views import MatchViewSet

        hook_name = {
            "post": "perform_create",
            "patch": "perform_update",
            "delete": "perform_destroy",
        }[method]

        original_hook = getattr(
            MatchViewSet,
            hook_name,
        )

        tie_id = self.tie.pk
        observed = {}

        def delete_tie_before_operation(
            view,
            argument,
        ):
            KnockoutTie.objects.filter(
                pk=tie_id
            ).delete()

            self.assertFalse(
                KnockoutTie.objects.filter(
                    pk=tie_id
                ).exists()
            )

            observed["fixtures_after_deletion"] = (
                self.fixture_snapshot()
            )

            return original_hook(
                view,
                argument,
            )

        client = staff_api_client(user=self.staff_user, raise_request_exception=False)

        with patch.object(
            MatchViewSet,
            hook_name,
            delete_tie_before_operation,
        ):
            if method == "delete":
                response = client.delete(url)
            else:
                response = getattr(client, method)(
                    url,
                    payload,
                    format="json",
                )

        self.assertIn(
            "fixtures_after_deletion",
            observed,
        )

        self.assertFalse(
            KnockoutTie.objects.filter(
                pk=tie_id
            ).exists()
        )

        self.assertEqual(
            self.fixture_snapshot(),
            observed["fixtures_after_deletion"],
        )

        self.assertEqual(
            response.status_code,
            400,
            getattr(response, "data", None),
        )

        self.assertIn(
            "knockout_tie",
            response.data,
        )

        return response

    def test_tie_deleted_before_fixture_creation_lock(self):
        self.execute_after_tie_deletion(
            "post",
            self.list_url,
            self.payload.copy(),
        )

        self.assertEqual(
            Match.objects.count(),
            0,
        )

    def test_tie_deleted_before_fixture_update_lock(self):
        fixture = self.create_fixture()

        url = reverse(
            "fixture-detail",
            args=[fixture.pk],
        )

        self.execute_after_tie_deletion(
            "patch",
            url,
            {"matchweek": 5},
        )

        fixture.refresh_from_db()

        self.assertIsNone(
            fixture.knockout_tie_id
        )

        self.assertEqual(
            fixture.status,
            "SCHEDULED",
        )

        self.assertIsNone(
            fixture.matchweek
        )

    def test_tie_deleted_before_fixture_deletion_lock(self):
        fixture = self.create_fixture()

        url = reverse(
            "fixture-detail",
            args=[fixture.pk],
        )

        self.execute_after_tie_deletion(
            "delete",
            url,
        )

        self.assertTrue(
            Match.objects.filter(
                pk=fixture.pk
            ).exists()
        )

        fixture.refresh_from_db()

        self.assertIsNone(
            fixture.knockout_tie_id
        )


class FixtureCompetitionEntryRaceTests(TransactionTestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

        # Remove the knockout tie so that entry deletion
        # is not blocked by knockout participation.
        self.tie.delete()

        self.payload = {
            **self.payload,
            "league": self.league.pk,
            "knockout_tie": None,
            "leg": None,
            "matchweek": 1,
        }

    def fixture_snapshot(self):
        return list(
            Match.objects.order_by("pk").values()
        )

    def assert_entry_deletion_race(
        self,
        club,
        expected_field,
    ):
        from unittest.mock import patch
        from fixtures.views import MatchViewSet

        entry = CompetitionEntry.objects.get(
            season=self.season,
            club=club,
        )

        entry_id = entry.pk

        entry_url = reverse(
            "competition-entry-detail",
            args=[entry_id],
        )

        original_fixtures = self.fixture_snapshot()

        original_create = MatchViewSet.perform_create

        observed = {}

        def delete_entry_before_creation(
            view,
            serializer,
        ):
            deletion_client = staff_api_client(user=self.staff_user)

            deletion_response = deletion_client.delete(
                entry_url
            )

            observed["deletion_status"] = (
                deletion_response.status_code
            )

            self.assertEqual(
                deletion_response.status_code,
                204,
                getattr(deletion_response, "data", None),
            )

            self.assertFalse(
                CompetitionEntry.objects.filter(
                    pk=entry_id
                ).exists()
            )

            return original_create(
                view,
                serializer,
            )

        client = staff_api_client(user=self.staff_user, raise_request_exception=False)

        with patch.object(
            MatchViewSet,
            "perform_create",
            delete_entry_before_creation,
        ):
            response = client.post(
                self.list_url,
                self.payload.copy(),
                format="json",
            )

        self.assertEqual(
            observed.get("deletion_status"),
            204,
        )

        self.assertFalse(
            CompetitionEntry.objects.filter(
                pk=entry_id
            ).exists()
        )

        self.assertEqual(
            response.status_code,
            400,
            getattr(response, "data", None),
        )

        self.assertIn(
            expected_field,
            response.data,
        )

        self.assertEqual(
            self.fixture_snapshot(),
            original_fixtures,
        )

    def test_home_entry_deleted_before_fixture_save(self):
        self.assert_entry_deletion_race(
            self.barcelona,
            "home_club",
        )

    def test_away_entry_deleted_before_fixture_save(self):
        self.assert_entry_deletion_race(
            self.real_madrid,
            "away_club",
        )


class FixtureCompetitionEntryReassignmentRaceTests(
    TransactionTestCase
):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

        self.tie.delete()

        self.payload = {
            **self.payload,
            "league": self.league.pk,
            "knockout_tie": None,
            "leg": None,
            "matchweek": 1,
        }

        self.replacement_club = Club.objects.create(
            name="Atletico Madrid",
            short_name="ATM",
            league=self.league,
            city="Madrid",
            stadium_name="Metropolitano",
        )

        self.previous_season = Season.objects.create(
            competition=self.season.competition,
            name="2025/26",
            start_date=date(2025, 7, 1),
            end_date=date(2026, 6, 30),
            is_current=False,
        )

    def fixture_snapshot(self):
        return list(
            Match.objects.order_by("pk").values()
        )

    def assert_entry_reassignment_race(
        self,
        club,
        entry_changes,
        expected_field,
    ):
        from unittest.mock import patch
        from fixtures.views import MatchViewSet

        entry = CompetitionEntry.objects.get(
            season=self.season,
            club=club,
        )

        entry_url = reverse(
            "competition-entry-detail",
            args=[entry.pk],
        )

        original_fixtures = self.fixture_snapshot()

        original_create = MatchViewSet.perform_create

        observed = {}

        def reassign_entry_before_creation(
            view,
            serializer,
        ):
            entry_client = staff_api_client(user=self.staff_user)

            update_response = entry_client.patch(
                entry_url,
                entry_changes,
                format="json",
            )

            observed["update_status"] = (
                update_response.status_code
            )

            self.assertEqual(
                update_response.status_code,
                200,
                update_response.data,
            )

            entry.refresh_from_db()

            for field, value in entry_changes.items():
                self.assertEqual(
                    getattr(entry, f"{field}_id"),
                    value,
                )

            self.assertFalse(
                CompetitionEntry.objects.filter(
                    season=self.season,
                    club=club,
                ).exists()
            )

            return original_create(
                view,
                serializer,
            )

        with patch.object(
            MatchViewSet,
            "perform_create",
            reassign_entry_before_creation,
        ):
            response = self.client.post(
                self.list_url,
                self.payload.copy(),
                format="json",
            )

        self.assertEqual(
            observed.get("update_status"),
            200,
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(
            expected_field,
            response.data,
        )

        self.assertEqual(
            self.fixture_snapshot(),
            original_fixtures,
        )

        entry.refresh_from_db()

        for field, value in entry_changes.items():
            self.assertEqual(
                getattr(entry, f"{field}_id"),
                value,
            )

        self.assertFalse(
            CompetitionEntry.objects.filter(
                season=self.season,
                club=club,
            ).exists()
        )

    def test_home_entry_club_reassigned_before_fixture_save(
        self,
    ):
        self.assert_entry_reassignment_race(
            self.barcelona,
            {"club": self.replacement_club.pk},
            "home_club",
        )

    def test_away_entry_club_reassigned_before_fixture_save(
        self,
    ):
        self.assert_entry_reassignment_race(
            self.real_madrid,
            {"club": self.replacement_club.pk},
            "away_club",
        )

    def test_home_entry_season_reassigned_before_fixture_save(
        self,
    ):
        self.assert_entry_reassignment_race(
            self.barcelona,
            {"season": self.previous_season.pk},
            "home_club",
        )

    def test_away_entry_season_reassigned_before_fixture_save(
        self,
    ):
        self.assert_entry_reassignment_race(
            self.real_madrid,
            {"season": self.previous_season.pk},
            "away_club",
        )


class FixtureKnockoutParticipantRaceTests(
    TransactionTestCase
):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

        self.replacement_club = Club.objects.create(
            name="Atletico Madrid",
            short_name="ATM",
            league=self.league,
            city="Madrid",
            stadium_name="Metropolitano",
        )

        CompetitionEntry.objects.create(
            season=self.season,
            club=self.replacement_club,
        )

    def fixture_snapshot(self):
        return list(
            Match.objects.order_by("pk").values()
        )

    def create_fixture(self):
        response = self.client.post(
            self.list_url,
            self.payload.copy(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        return Match.objects.get(
            pk=response.data["id"]
        )

    def assert_participant_change_race(
        self,
        method,
        participant_field,
    ):
        from unittest.mock import patch
        from competitions.models import KnockoutTie
        from fixtures.views import MatchViewSet

        if method == "post":
            hook_name = "perform_create"
            url = self.list_url
            payload = self.payload.copy()
        else:
            fixture = self.create_fixture()

            hook_name = "perform_update"

            url = reverse(
                "fixture-detail",
                args=[fixture.pk],
            )

            payload = {"matchweek": 5}

        original_fixtures = self.fixture_snapshot()

        original_hook = getattr(
            MatchViewSet,
            hook_name,
        )

        observed = {}

        def change_participant_before_lock(
            view,
            serializer,
        ):
            updated = KnockoutTie.objects.filter(
                pk=self.tie.pk
            ).update(
                **{
                    f"{participant_field}_id":
                        self.replacement_club.pk
                }
            )

            self.assertEqual(updated, 1)

            self.tie.refresh_from_db()

            self.assertEqual(
                getattr(
                    self.tie,
                    f"{participant_field}_id",
                ),
                self.replacement_club.pk,
            )

            observed["participant_changed"] = True

            return original_hook(
                view,
                serializer,
            )

        client = staff_api_client(user=self.staff_user, raise_request_exception=False)

        with patch.object(
            MatchViewSet,
            hook_name,
            change_participant_before_lock,
        ):
            response = getattr(client, method)(
                url,
                payload,
                format="json",
            )

        self.assertTrue(
            observed.get("participant_changed")
        )

        self.assertEqual(
            response.status_code,
            400,
            getattr(response, "data", None),
        )

        self.assertIn(
            "knockout_tie",
            response.data,
        )

        self.assertEqual(
            self.fixture_snapshot(),
            original_fixtures,
        )

        self.tie.refresh_from_db()

        self.assertEqual(
            getattr(
                self.tie,
                f"{participant_field}_id",
            ),
            self.replacement_club.pk,
        )

        self.assertFalse(
            self.tie.is_completed
        )

        self.assertIsNone(
            self.tie.winner_id
        )

    def test_home_participant_changed_before_creation(
        self,
    ):
        self.assert_participant_change_race(
            "post",
            "home_club",
        )

    def test_away_participant_changed_before_creation(
        self,
    ):
        self.assert_participant_change_race(
            "post",
            "away_club",
        )

    def test_home_participant_changed_before_update(
        self,
    ):
        self.assert_participant_change_race(
            "patch",
            "home_club",
        )

    def test_away_participant_changed_before_update(
        self,
    ):
        self.assert_participant_change_race(
            "patch",
            "away_club",
        )


class FixtureKnockoutRoundFormatRaceTests(
    TransactionTestCase
):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

    def fixture_snapshot(self):
        return list(
            Match.objects.order_by("pk").values()
        )

    def create_fixture(self, payload):
        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        return Match.objects.get(
            pk=response.data["id"]
        )

    def second_leg_payload(self):
        return KnockoutFixtureCreationTests.second_leg_payload(
            self
        )

    def assert_format_change_race(
        self,
        method,
        leg,
        original_format,
        new_format,
        expected_status,
    ):
        from unittest.mock import patch
        from competitions.models import KnockoutRound
        from fixtures.views import MatchViewSet

        self.round.tie_format = original_format
        self.round.save(
            update_fields=["tie_format"]
        )

        fixture_payload = (
            self.second_leg_payload()
            if leg == 2
            else self.payload.copy()
        )

        fixture = None

        if method == "post":
            hook_name = "perform_create"
            url = self.list_url
            payload = fixture_payload
        else:
            fixture = self.create_fixture(
                fixture_payload
            )

            hook_name = "perform_update"

            url = reverse(
                "fixture-detail",
                args=[fixture.pk],
            )

            payload = {"matchweek": 5}

        original_fixtures = self.fixture_snapshot()

        original_hook = getattr(
            MatchViewSet,
            hook_name,
        )

        observed = {}

        def change_format_before_lock(
            view,
            serializer,
        ):
            updated = KnockoutRound.objects.filter(
                pk=self.round.pk
            ).update(
                tie_format=new_format
            )

            self.assertEqual(updated, 1)

            self.round.refresh_from_db()

            self.assertEqual(
                self.round.tie_format,
                new_format,
            )

            observed["format_changed"] = True

            return original_hook(
                view,
                serializer,
            )

        client = staff_api_client(user=self.staff_user, raise_request_exception=False)

        with patch.object(
            MatchViewSet,
            hook_name,
            change_format_before_lock,
        ):
            response = getattr(client, method)(
                url,
                payload,
                format="json",
            )

        self.assertTrue(
            observed.get("format_changed")
        )

        self.assertEqual(
            response.status_code,
            expected_status,
            getattr(response, "data", None),
        )

        self.round.refresh_from_db()

        self.assertEqual(
            self.round.tie_format,
            new_format,
        )

        self.tie.refresh_from_db()

        self.assertFalse(
            self.tie.is_completed
        )

        self.assertIsNone(
            self.tie.winner_id
        )

        if expected_status == 400:
            self.assertIn(
                "leg",
                response.data,
            )

            self.assertEqual(
                self.fixture_snapshot(),
                original_fixtures,
            )

        elif method == "post":
            self.assertEqual(
                Match.objects.count(),
                len(original_fixtures) + 1,
            )

            created = Match.objects.get(
                pk=response.data["id"]
            )

            self.assertEqual(
                created.knockout_tie_id,
                self.tie.pk,
            )

            self.assertEqual(created.leg, leg)

            self.assertEqual(
                list(
                    Match.objects.exclude(
                        pk=created.pk
                    ).order_by("pk").values()
                ),
                original_fixtures,
            )

        else:
            fixture.refresh_from_db()

            self.assertEqual(
                fixture.matchweek,
                5,
            )

            self.assertEqual(
                fixture.leg,
                leg,
            )

            expected_fixtures = [
                {
                    **row,
                    "matchweek": 5,
                }
                if row["id"] == fixture.pk
                else row
                for row in original_fixtures
            ]

            self.assertEqual(
                self.fixture_snapshot(),
                expected_fixtures,
            )

    def test_second_leg_creation_rejected_after_format_change(
        self,
    ):
        self.assert_format_change_race(
            "post",
            2,
            "TWO_LEGGED",
            "SINGLE_LEG",
            400,
        )

    def test_second_leg_update_rejected_after_format_change(
        self,
    ):
        self.assert_format_change_race(
            "patch",
            2,
            "TWO_LEGGED",
            "SINGLE_LEG",
            400,
        )

    def test_first_leg_creation_allowed_after_format_change(
        self,
    ):
        self.assert_format_change_race(
            "post",
            1,
            "SINGLE_LEG",
            "TWO_LEGGED",
            201,
        )

    def test_first_leg_update_allowed_after_format_change(
        self,
    ):
        self.assert_format_change_race(
            "patch",
            1,
            "SINGLE_LEG",
            "TWO_LEGGED",
            200,
        )


class FixtureStaleStateProtectionTests(TestCase):

    def setUp(self):
        KnockoutFixtureCreationTests.setUp(self)

        response = self.client.post(
            self.list_url,
            self.payload.copy(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.fixture = Match.objects.get(
            pk=response.data["id"]
        )

        self.detail_url = reverse(
            "fixture-detail",
            args=[self.fixture.pk],
        )

    def database_snapshot(self):
        from competitions.models import (
            KnockoutRound,
            KnockoutTie,
        )

        return {
            "fixtures": list(
                Match.objects.order_by("pk").values()
            ),
            "ties": list(
                KnockoutTie.objects.order_by("pk").values()
            ),
            "rounds": list(
                KnockoutRound.objects.order_by("pk").values()
            ),
            "clubs": list(
                Club.objects.order_by("pk").values()
            ),
            "entries": list(
                CompetitionEntry.objects.order_by("pk").values()
            ),
            "seasons": list(
                Season.objects.order_by("pk").values()
            ),
            "competitions": list(
                Competition.objects.order_by("pk").values()
            ),
            "leagues": list(
                League.objects.order_by("pk").values()
            ),
        }

    def assert_stale_fixture_rejected(
        self,
        method,
        payload=None,
    ):
        from unittest.mock import patch
        from competitions.models import KnockoutTie
        from fixtures.views import MatchViewSet

        hook_name = {
            "patch": "perform_update",
            "put": "perform_update",
            "delete": "perform_destroy",
        }[method]

        original_hook = getattr(
            MatchViewSet,
            hook_name,
        )

        fixture_id = self.fixture.pk
        tie_id = self.tie.pk

        original_state = self.database_snapshot()

        observed = {}

        def detach_fixture_before_operation(
            view,
            argument,
        ):
            original_fixture = (
                argument
                if method == "delete"
                else argument.instance
            )

            self.assertEqual(
                original_fixture.pk,
                fixture_id,
            )

            self.assertEqual(
                original_fixture.knockout_tie_id,
                tie_id,
            )

            updated = Match.objects.filter(
                pk=fixture_id,
            ).update(
                knockout_tie=None,
                leg=None,
            )

            self.assertEqual(updated, 1)

            self.assertTrue(
                KnockoutTie.objects.filter(
                    pk=tie_id,
                ).exists()
            )

            # The previously retrieved object remains stale.
            self.assertEqual(
                original_fixture.knockout_tie_id,
                tie_id,
            )

            observed["state_after_detachment"] = (
                self.database_snapshot()
            )

            return original_hook(
                view,
                argument,
            )

        with patch.object(
            MatchViewSet,
            hook_name,
            autospec=True,
            side_effect=detach_fixture_before_operation,
        ) as mocked_hook:

            request = getattr(self.client, method)

            if method == "delete":
                response = request(self.detail_url)
            else:
                response = request(
                    self.detail_url,
                    payload,
                    format="json",
                )

            mocked_hook.assert_called_once()

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn(
            "The fixture has changed. "
            "Please retry your request.",
            str(response.data),
        )

        self.assertIn(
            "state_after_detachment",
            observed,
        )

        expected_state = {
            key: [record.copy() for record in records]
            for key, records in original_state.items()
        }

        for record in expected_state["fixtures"]:
            if record["id"] == fixture_id:
                record["knockout_tie_id"] = None
                record["leg"] = None

        self.assertEqual(
            observed["state_after_detachment"],
            expected_state,
        )

        self.assertEqual(
            self.database_snapshot(),
            expected_state,
        )

        self.fixture.refresh_from_db()
        self.tie.refresh_from_db()

        self.assertIsNone(
            self.fixture.knockout_tie_id
        )

        self.assertIsNone(self.fixture.leg)

        self.assertFalse(self.tie.is_completed)
        self.assertIsNone(self.tie.winner_id)

    def test_patch_rejects_stale_knockout_relationship(self):
        self.assert_stale_fixture_rejected(
            "patch",
            {
                "kickoff": "2027-04-15T20:00:00Z",
            },
        )

    def test_put_rejects_stale_knockout_relationship(self):
        self.assert_stale_fixture_rejected(
            "put",
            {
                **self.payload,
                "kickoff": "2027-04-15T20:00:00Z",
            },
        )

    def test_delete_rejects_stale_knockout_relationship(self):
        self.assert_stale_fixture_rejected(
            "delete",
        )


class FixtureModelStringRepresentationTests(TestCase):

    def setUp(self):
        FixtureAPITests.setUp(self)

    def test_fixture_string_representation(self):
        fixture = Match.objects.get(
            pk=self.fixture.pk,
        )

        self.assertEqual(
            str(fixture),
            "Liverpool vs Arsenal",
        )
