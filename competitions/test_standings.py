from datetime import date

from django.test import TestCase
from django.utils import timezone

from clubs.models import Club
from leagues.models import League
from competitions.models import (
    Competition,
    Season,
    CompetitionEntry,
)
from competitions.standings import calculate_standings
from fixtures.models import Match


class StandingsTestBase(TestCase):

    def setUp(self):
        self.league = League.objects.create(
            name="Premier League",
            country="England",
        )

        self.competition = Competition.objects.create(
            name="Premier League",
            country="England",
            competition_type="LEAGUE",
        )

        self.season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
        )

        self.liverpool = self.create_club(
            "Liverpool", "LIV"
        )
        self.arsenal = self.create_club(
            "Arsenal", "ARS"
        )
        self.man_city = self.create_club(
            "Manchester City", "MCI"
        )
        self.chelsea = self.create_club(
            "Chelsea", "CHE"
        )

    def create_club(self, name, short_name):
        club = Club.objects.create(
            name=name,
            short_name=short_name,
            league=self.league,
            city="Test City",
            stadium_name="Test Stadium",
        )

        CompetitionEntry.objects.create(
            season=self.season,
            club=club,
        )

        return club

    def create_match(
        self,
        home,
        away,
        home_score,
        away_score,
        status="FINISHED",
    ):
        return Match.objects.create(
            league=self.league,
            season=self.season,
            home_club=home,
            away_club=away,
            home_score=home_score,
            away_score=away_score,
            kickoff=timezone.now(),
            status=status,
        )


class StandingsCalculationTests(StandingsTestBase):

    def test_standings_without_matches(self):
        table = calculate_standings(self.season)

        self.assertEqual(len(table), 4)

        for row in table:
            self.assertEqual(row["played"], 0)
            self.assertEqual(row["won"], 0)
            self.assertEqual(row["drawn"], 0)
            self.assertEqual(row["lost"], 0)
            self.assertEqual(row["goals_for"], 0)
            self.assertEqual(row["goals_against"], 0)
            self.assertEqual(row["goal_difference"], 0)
            self.assertEqual(row["points"], 0)

    def test_home_win(self):
        self.create_match(
            self.liverpool, self.arsenal, 2, 0
        )

        table = calculate_standings(self.season)
        rows = {row["club_id"]: row for row in table}

        home = rows[self.liverpool.id]
        away = rows[self.arsenal.id]

        self.assertEqual(home["played"], 1)
        self.assertEqual(home["won"], 1)
        self.assertEqual(home["points"], 3)
        self.assertEqual(home["goal_difference"], 2)

        self.assertEqual(away["played"], 1)
        self.assertEqual(away["lost"], 1)
        self.assertEqual(away["points"], 0)
        self.assertEqual(away["goal_difference"], -2)

    def test_away_win(self):
        self.create_match(
            self.liverpool, self.arsenal, 0, 2
        )

        table = calculate_standings(self.season)
        rows = {row["club_id"]: row for row in table}

        self.assertEqual(rows[self.arsenal.id]["won"], 1)
        self.assertEqual(rows[self.arsenal.id]["points"], 3)
        self.assertEqual(rows[self.liverpool.id]["lost"], 1)
        self.assertEqual(rows[self.liverpool.id]["points"], 0)

    def test_draw(self):
        self.create_match(
            self.liverpool, self.arsenal, 1, 1
        )

        table = calculate_standings(self.season)
        rows = {row["club_id"]: row for row in table}

        for club in (self.liverpool, self.arsenal):
            row = rows[club.id]

            self.assertEqual(row["played"], 1)
            self.assertEqual(row["drawn"], 1)
            self.assertEqual(row["points"], 1)
            self.assertEqual(row["goal_difference"], 0)

    def test_multiple_match_standings(self):
        self.create_match(
            self.liverpool, self.arsenal, 2, 0
        )
        self.create_match(
            self.man_city, self.chelsea, 1, 1
        )
        self.create_match(
            self.arsenal, self.chelsea, 3, 1
        )
        self.create_match(
            self.liverpool, self.man_city, 0, 1
        )

        table = calculate_standings(self.season)

        expected = [
            (self.man_city.id, 2, 1, 1, 0, 2, 1, 1, 4),
            (self.liverpool.id, 2, 1, 0, 1, 2, 1, 1, 3),
            (self.arsenal.id, 2, 1, 0, 1, 3, 3, 0, 3),
            (self.chelsea.id, 2, 0, 1, 1, 2, 4, -2, 1),
        ]

        self.assertEqual(len(table), 4)

        for position, (row, expected_row) in enumerate(
            zip(table, expected), start=1
        ):
            actual = (
                row["club_id"],
                row["played"],
                row["won"],
                row["drawn"],
                row["lost"],
                row["goals_for"],
                row["goals_against"],
                row["goal_difference"],
                row["points"],
            )

            self.assertEqual(actual, expected_row)
            self.assertEqual(row["position"], position)


class StandingsRankingTests(StandingsTestBase):

    def test_ranking_by_points(self):
        self.create_match(
            self.liverpool, self.arsenal, 1, 0
        )
        self.create_match(
            self.man_city, self.chelsea, 5, 0
        )
        self.create_match(
            self.liverpool, self.chelsea, 1, 0
        )

        table = calculate_standings(self.season)

        self.assertEqual(table[0]["club_id"], self.liverpool.id)
        self.assertEqual(table[0]["points"], 6)

        self.assertEqual(table[1]["club_id"], self.man_city.id)
        self.assertEqual(table[1]["points"], 3)

        self.assertLess(
            table[0]["goal_difference"],
            table[1]["goal_difference"],
        )

    def test_ranking_by_goal_difference(self):
        self.create_match(
            self.liverpool, self.arsenal, 3, 0
        )
        self.create_match(
            self.man_city, self.chelsea, 1, 0
        )

        table = calculate_standings(self.season)

        self.assertEqual(table[0]["club_id"], self.liverpool.id)
        self.assertEqual(table[1]["club_id"], self.man_city.id)

        self.assertEqual(table[0]["points"], 3)
        self.assertEqual(table[1]["points"], 3)

        self.assertEqual(table[0]["goal_difference"], 3)
        self.assertEqual(table[1]["goal_difference"], 1)

    def test_ranking_by_goals_scored(self):
        self.create_match(
            self.liverpool, self.arsenal, 3, 1
        )
        self.create_match(
            self.man_city, self.chelsea, 2, 0
        )

        table = calculate_standings(self.season)

        self.assertEqual(table[0]["club_id"], self.liverpool.id)
        self.assertEqual(table[1]["club_id"], self.man_city.id)

        self.assertEqual(table[0]["points"], 3)
        self.assertEqual(table[1]["points"], 3)

        self.assertEqual(table[0]["goal_difference"], 2)
        self.assertEqual(table[1]["goal_difference"], 2)

        self.assertEqual(table[0]["goals_for"], 3)
        self.assertEqual(table[1]["goals_for"], 2)

    def test_ranking_by_alphabetical_order(self):
        table = calculate_standings(self.season)

        expected_names = [
            "Arsenal",
            "Chelsea",
            "Liverpool",
            "Manchester City",
        ]

        self.assertEqual(
            [row["club_name"] for row in table],
            expected_names,
        )

        self.assertEqual(
            [row["position"] for row in table],
            [1, 2, 3, 4],
        )


class StandingsFilteringTests(StandingsTestBase):

    def test_unfinished_matches_are_excluded(self):
        for status in (
            "SCHEDULED",
            "LIVE",
            "POSTPONED",
            "CANCELLED",
        ):
            with self.subTest(status=status):
                self.create_match(
                    self.liverpool,
                    self.arsenal,
                    2,
                    0,
                    status=status,
                )

        table = calculate_standings(self.season)

        for row in table:
            self.assertEqual(row["played"], 0)
            self.assertEqual(row["points"], 0)
            self.assertEqual(row["goals_for"], 0)

    def test_finished_matches_with_missing_scores(self):
        for home_score, away_score in (
            (None, None),
            (2, None),
            (None, 1),
        ):
            self.create_match(
                self.liverpool,
                self.arsenal,
                home_score,
                away_score,
            )

        table = calculate_standings(self.season)

        for row in table:
            self.assertEqual(row["played"], 0)
            self.assertEqual(row["points"], 0)

    def test_matches_from_another_season_are_excluded(self):
        previous_season = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 8, 1),
            end_date=date(2026, 5, 31),
        )

        for club in (self.liverpool, self.arsenal):
            CompetitionEntry.objects.create(
                season=previous_season,
                club=club,
            )

        match = self.create_match(
            self.liverpool,
            self.arsenal,
            5,
            0,
        )

        match.season = previous_season
        match.save(update_fields=["season"])

        current_table = calculate_standings(self.season)

        for row in current_table:
            self.assertEqual(row["played"], 0)
            self.assertEqual(row["points"], 0)

        previous_table = calculate_standings(previous_season)

        self.assertEqual(len(previous_table), 2)
        self.assertEqual(
            previous_table[0]["club_id"],
            self.liverpool.id,
        )
        self.assertEqual(previous_table[0]["points"], 3)
        self.assertEqual(previous_table[0]["goals_for"], 5)

    def test_unregistered_club_matches_are_excluded(self):
        unregistered_club = Club.objects.create(
            name="Everton",
            short_name="EVE",
            league=self.league,
            city="Liverpool",
            stadium_name="Test Stadium",
        )

        self.create_match(
            self.liverpool,
            unregistered_club,
            3,
            0,
        )

        self.create_match(
            unregistered_club,
            self.arsenal,
            0,
            2,
        )

        table = calculate_standings(self.season)

        self.assertEqual(len(table), 4)

        self.assertNotIn(
            unregistered_club.id,
            [row["club_id"] for row in table],
        )

        for row in table:
            self.assertEqual(row["played"], 0)
            self.assertEqual(row["points"], 0)

    def test_season_without_registered_clubs(self):
        empty_season = Season.objects.create(
            competition=self.competition,
            name="2027/28",
            start_date=date(2027, 8, 1),
            end_date=date(2028, 5, 31),
        )

        table = calculate_standings(empty_season)

        self.assertEqual(table, [])

    def test_goalless_draw_is_included(self):
        self.create_match(
            self.liverpool,
            self.arsenal,
            0,
            0,
        )

        table = calculate_standings(self.season)
        rows = {row["club_id"]: row for row in table}

        for club in (self.liverpool, self.arsenal):
            row = rows[club.id]

            self.assertEqual(row["played"], 1)
            self.assertEqual(row["drawn"], 1)
            self.assertEqual(row["points"], 1)
            self.assertEqual(row["goals_for"], 0)
            self.assertEqual(row["goals_against"], 0)
            self.assertEqual(row["goal_difference"], 0)


class StandingsKnockoutExclusionTests(StandingsTestBase):

    def test_knockout_matches_are_excluded(self):
        from competitions.models import (
            KnockoutRound,
            KnockoutTie,
        )

        self.competition.competition_type = "CONTINENTAL_CUP"
        self.competition.save(
            update_fields=["competition_type"]
        )

        # League-stage fixture
        self.create_match(
            self.liverpool,
            self.arsenal,
            2,
            0,
        )

        knockout_round = KnockoutRound.objects.create(
            season=self.season,
            name="ROUND_OF_16",
            order=1,
            tie_format="SINGLE_LEG",
        )

        knockout_tie = KnockoutTie.objects.create(
            knockout_round=knockout_round,
            home_club=self.liverpool,
            away_club=self.arsenal,
            winner=self.arsenal,
            is_completed=True,
        )

        # Knockout-stage fixture
        Match.objects.create(
            season=self.season,
            knockout_tie=knockout_tie,
            home_club=self.liverpool,
            away_club=self.arsenal,
            home_score=0,
            away_score=5,
            kickoff=timezone.now(),
            status="FINISHED",
            leg=1,
        )

        table = calculate_standings(self.season)

        rows = {
            row["club_id"]: row
            for row in table
        }

        liverpool = rows[self.liverpool.id]
        arsenal = rows[self.arsenal.id]

        self.assertEqual(liverpool["played"], 1)
        self.assertEqual(liverpool["won"], 1)
        self.assertEqual(liverpool["lost"], 0)
        self.assertEqual(liverpool["points"], 3)
        self.assertEqual(liverpool["goals_for"], 2)
        self.assertEqual(liverpool["goals_against"], 0)
        self.assertEqual(liverpool["goal_difference"], 2)

        self.assertEqual(arsenal["played"], 1)
        self.assertEqual(arsenal["won"], 0)
        self.assertEqual(arsenal["lost"], 1)
        self.assertEqual(arsenal["points"], 0)
        self.assertEqual(arsenal["goals_for"], 0)
        self.assertEqual(arsenal["goals_against"], 2)
        self.assertEqual(arsenal["goal_difference"], -2)

        self.assertEqual(
            table[0]["club_id"],
            self.liverpool.id,
        )


class StandingsAPITests(StandingsTestBase):

    def setUp(self):
        super().setUp()

        from rest_framework.test import APIClient
        from django.urls import reverse

        self.client = APIClient()
        self.url = reverse(
            "season-standings",
            kwargs={"pk": self.season.id},
        )

    def test_get_standings_success(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertIn("competition", response.data)
        self.assertIn("season", response.data)
        self.assertIn("standings", response.data)
        self.assertEqual(len(response.data["standings"]), 4)

    def test_standings_competition_and_season_metadata(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["competition"],
            self.competition.name,
        )
        self.assertEqual(
            response.data["season"],
            self.season.name,
        )

    def test_standings_statistics_and_ranking(self):
        self.create_match(
            self.liverpool, self.arsenal, 3, 1
        )
        self.create_match(
            self.man_city, self.chelsea, 1, 1
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        table = response.data["standings"]

        expected_order = [
            self.liverpool.id,
            self.chelsea.id,
            self.man_city.id,
            self.arsenal.id,
        ]

        self.assertEqual(
            [row["club_id"] for row in table],
            expected_order,
        )

        self.assertEqual(
            [row["position"] for row in table],
            [1, 2, 3, 4],
        )

        leader = table[0]

        self.assertEqual(leader["club_name"], "Liverpool")
        self.assertEqual(leader["played"], 1)
        self.assertEqual(leader["won"], 1)
        self.assertEqual(leader["drawn"], 0)
        self.assertEqual(leader["lost"], 0)
        self.assertEqual(leader["goals_for"], 3)
        self.assertEqual(leader["goals_against"], 1)
        self.assertEqual(leader["goal_difference"], 2)
        self.assertEqual(leader["points"], 3)

    def test_standings_without_matches(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["standings"]), 4)

        for row in response.data["standings"]:
            for field in (
                "played",
                "won",
                "drawn",
                "lost",
                "goals_for",
                "goals_against",
                "goal_difference",
                "points",
            ):
                self.assertEqual(row[field], 0)

    def test_standings_without_registered_clubs(self):
        from django.urls import reverse

        empty_season = Season.objects.create(
            competition=self.competition,
            name="2027/28",
            start_date=date(2027, 8, 1),
            end_date=date(2028, 5, 31),
        )

        url = reverse(
            "season-standings",
            kwargs={"pk": empty_season.id},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["standings"], [])

    def test_nonexistent_season_returns_404(self):
        from django.urls import reverse

        url = reverse(
            "season-standings",
            kwargs={"pk": 999999},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_standings_api_season_isolation(self):
        previous_season = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 8, 1),
            end_date=date(2026, 5, 31),
        )

        for club in (self.liverpool, self.arsenal):
            CompetitionEntry.objects.create(
                season=previous_season,
                club=club,
            )

        Match.objects.create(
            league=self.league,
            season=previous_season,
            home_club=self.liverpool,
            away_club=self.arsenal,
            home_score=5,
            away_score=0,
            kickoff=timezone.now(),
            status="FINISHED",
        )

        self.create_match(
            self.liverpool, self.arsenal, 1, 0
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        leader = response.data["standings"][0]

        self.assertEqual(leader["club_id"], self.liverpool.id)
        self.assertEqual(leader["played"], 1)
        self.assertEqual(leader["points"], 3)
        self.assertEqual(leader["goals_for"], 1)

    def test_standings_api_excludes_knockout_matches(self):
        from competitions.models import (
            KnockoutRound,
            KnockoutTie,
        )

        self.competition.competition_type = "CONTINENTAL_CUP"
        self.competition.save(
            update_fields=["competition_type"]
        )

        self.create_match(
            self.liverpool, self.arsenal, 2, 0
        )

        knockout_round = KnockoutRound.objects.create(
            season=self.season,
            name="ROUND_OF_16",
            order=1,
            tie_format="SINGLE_LEG",
        )

        knockout_tie = KnockoutTie.objects.create(
            knockout_round=knockout_round,
            home_club=self.liverpool,
            away_club=self.arsenal,
            winner=self.arsenal,
            is_completed=True,
        )

        Match.objects.create(
            season=self.season,
            knockout_tie=knockout_tie,
            home_club=self.liverpool,
            away_club=self.arsenal,
            home_score=0,
            away_score=5,
            kickoff=timezone.now(),
            status="FINISHED",
            leg=1,
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        rows = {
            row["club_id"]: row
            for row in response.data["standings"]
        }

        liverpool = rows[self.liverpool.id]
        arsenal = rows[self.arsenal.id]

        self.assertEqual(liverpool["played"], 1)
        self.assertEqual(liverpool["points"], 3)
        self.assertEqual(liverpool["goals_for"], 2)
        self.assertEqual(liverpool["goals_against"], 0)

        self.assertEqual(arsenal["played"], 1)
        self.assertEqual(arsenal["points"], 0)
        self.assertEqual(arsenal["goals_for"], 0)
        self.assertEqual(arsenal["goals_against"], 2)
