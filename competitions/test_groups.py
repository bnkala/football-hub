from datetime import date

from django.test import TestCase
from django.utils import timezone

from clubs.models import Club
from leagues.models import League
from competitions.models import (
    Competition,
    Season,
    CompetitionEntry,
    CompetitionGroup,
)
from competitions.serializers import CompetitionEntrySerializer
from fixtures.models import Match


class GroupTestBase(TestCase):
    def setUp(self):
        self.league = League.objects.create(
            name="Premier League",
            country="England",
        )

        self.competition = Competition.objects.create(
            name="Champions League",
            competition_type="CONTINENTAL_CUP",
        )

        self.season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
        )

        self.previous_season = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 8, 1),
            end_date=date(2026, 5, 31),
        )

        self.group_a = CompetitionGroup.objects.create(
            season=self.season,
            name="Group A",
        )

        self.group_b = CompetitionGroup.objects.create(
            season=self.season,
            name="Group B",
        )

        self.previous_group = CompetitionGroup.objects.create(
            season=self.previous_season,
            name="Group A",
        )

        self.liverpool = self.create_club("Liverpool", "LIV")
        self.arsenal = self.create_club("Arsenal", "ARS")
        self.chelsea = self.create_club("Chelsea", "CHE")
        self.man_city = self.create_club("Manchester City", "MCI")

    def create_club(self, name, short_name):
        return Club.objects.create(
            name=name,
            short_name=short_name,
            league=self.league,
            city="Test City",
            stadium_name="Test Stadium",
        )

    def create_entry(self, club, group=None):
        return CompetitionEntry.objects.create(
            season=self.season,
            club=club,
            group=group,
        )

    def create_match(self, home, away):
        return Match.objects.create(
            league=self.league,
            season=self.season,
            home_club=home,
            away_club=away,
            kickoff=timezone.now(),
            status="SCHEDULED",
        )


class GroupAssignmentTests(GroupTestBase):

    def test_assign_group_from_same_season(self):
        serializer = CompetitionEntrySerializer(data={
            "season": self.season.id,
            "club": self.liverpool.id,
            "group": self.group_a.id,
        })

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

        entry = serializer.save()

        self.assertEqual(entry.group, self.group_a)

    def test_reject_group_from_different_season(self):
        serializer = CompetitionEntrySerializer(data={
            "season": self.season.id,
            "club": self.liverpool.id,
            "group": self.previous_group.id,
        })

        self.assertFalse(serializer.is_valid())
        self.assertIn("group", serializer.errors)

    def test_register_club_without_group(self):
        serializer = CompetitionEntrySerializer(data={
            "season": self.season.id,
            "club": self.liverpool.id,
        })

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

        entry = serializer.save()

        self.assertIsNone(entry.group)

    def test_change_group_before_fixtures_exist(self):
        entry = self.create_entry(
            self.liverpool,
            self.group_a,
        )

        serializer = CompetitionEntrySerializer(
            entry,
            data={"group": self.group_b.id},
            partial=True,
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

        serializer.save()
        entry.refresh_from_db()

        self.assertEqual(entry.group, self.group_b)

    def test_reject_group_change_after_fixtures_exist(self):
        entry = self.create_entry(
            self.liverpool,
            self.group_a,
        )

        self.create_entry(self.arsenal, self.group_a)
        self.create_match(self.liverpool, self.arsenal)

        serializer = CompetitionEntrySerializer(
            entry,
            data={"group": self.group_b.id},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("group", serializer.errors)

        entry.refresh_from_db()
        self.assertEqual(entry.group, self.group_a)

    def test_reject_group_removal_after_fixtures_exist(self):
        entry = self.create_entry(
            self.liverpool,
            self.group_a,
        )

        self.create_entry(self.arsenal, self.group_a)
        self.create_match(self.liverpool, self.arsenal)

        serializer = CompetitionEntrySerializer(
            entry,
            data={"group": None},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("group", serializer.errors)

        entry.refresh_from_db()
        self.assertEqual(entry.group, self.group_a)


from fixtures.serializers import MatchSerializer
from competitions.models import KnockoutRound, KnockoutTie


class GroupFixtureValidationTests(GroupTestBase):

    def create_fixture_payload(self, home, away):
        return {
            "league": self.league.id,
            "season": self.season.id,
            "home_club": home.id,
            "away_club": away.id,
            "kickoff": timezone.now().isoformat(),
            "status": "SCHEDULED",
        }

    def test_allow_fixture_between_same_group_clubs(self):
        self.create_entry(self.liverpool, self.group_a)
        self.create_entry(self.arsenal, self.group_a)

        serializer = MatchSerializer(
            data=self.create_fixture_payload(
                self.liverpool,
                self.arsenal,
            )
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

        match = serializer.save()
        self.assertEqual(match.season, self.season)

    def test_reject_fixture_between_different_groups(self):
        self.create_entry(self.liverpool, self.group_a)
        self.create_entry(self.chelsea, self.group_b)

        serializer = MatchSerializer(
            data=self.create_fixture_payload(
                self.liverpool,
                self.chelsea,
            )
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("away_club", serializer.errors)

    def test_reject_fixture_with_one_unassigned_club(self):
        self.create_entry(self.liverpool, self.group_a)
        self.create_entry(self.arsenal)

        serializer = MatchSerializer(
            data=self.create_fixture_payload(
                self.liverpool,
                self.arsenal,
            )
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("away_club", serializer.errors)

    def test_reject_fixture_with_two_unassigned_clubs(self):
        self.create_entry(self.liverpool)
        self.create_entry(self.arsenal)

        serializer = MatchSerializer(
            data=self.create_fixture_payload(
                self.liverpool,
                self.arsenal,
            )
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("away_club", serializer.errors)

    def test_allow_regular_league_fixture_without_groups(self):
        self.season.groups.all().delete()

        self.competition.competition_type = "LEAGUE"
        self.competition.save(
            update_fields=["competition_type"]
        )

        self.create_entry(self.liverpool)
        self.create_entry(self.arsenal)

        serializer = MatchSerializer(
            data=self.create_fixture_payload(
                self.liverpool,
                self.arsenal,
            )
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

        serializer.save()

    def test_allow_cross_group_knockout_fixture(self):
        self.create_entry(self.liverpool, self.group_a)
        self.create_entry(self.chelsea, self.group_b)

        knockout_round = KnockoutRound.objects.create(
            season=self.season,
            name="ROUND_OF_16",
            order=1,
            tie_format="SINGLE_LEG",
        )

        knockout_tie = KnockoutTie.objects.create(
            knockout_round=knockout_round,
            home_club=self.liverpool,
            away_club=self.chelsea,
        )

        payload = self.create_fixture_payload(
            self.liverpool,
            self.chelsea,
        )

        payload.update({
            "knockout_tie": knockout_tie.id,
            "leg": 1,
        })

        serializer = MatchSerializer(data=payload)

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

        match = serializer.save()

        self.assertEqual(
            match.knockout_tie,
            knockout_tie,
        )


class GroupValidationEdgeCaseTests(GroupTestBase):

    def test_allow_unchanged_group_after_fixtures_exist(self):
        entry = self.create_entry(
            self.liverpool,
            self.group_a,
        )

        self.create_entry(self.arsenal, self.group_a)
        self.create_match(self.liverpool, self.arsenal)

        serializer = CompetitionEntrySerializer(
            entry,
            data={"group": self.group_a.id},
            partial=True,
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_reject_cross_season_group_update(self):
        entry = self.create_entry(
            self.liverpool,
            self.group_a,
        )

        serializer = CompetitionEntrySerializer(
            entry,
            data={"group": self.previous_group.id},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("group", serializer.errors)

    def test_reject_group_change_for_away_club(self):
        self.create_entry(self.liverpool, self.group_a)

        entry = self.create_entry(
            self.arsenal,
            self.group_a,
        )

        self.create_match(self.liverpool, self.arsenal)

        serializer = CompetitionEntrySerializer(
            entry,
            data={"group": self.group_b.id},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("group", serializer.errors)

    def test_reject_fixture_update_to_different_group(self):
        self.create_entry(self.liverpool, self.group_a)
        self.create_entry(self.arsenal, self.group_a)
        self.create_entry(self.chelsea, self.group_b)

        match = self.create_match(
            self.liverpool,
            self.arsenal,
        )

        serializer = MatchSerializer(
            match,
            data={"away_club": self.chelsea.id},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("away_club", serializer.errors)

    def test_allow_score_update_for_same_group_fixture(self):
        self.create_entry(self.liverpool, self.group_a)
        self.create_entry(self.arsenal, self.group_a)

        match = self.create_match(
            self.liverpool,
            self.arsenal,
        )

        serializer = MatchSerializer(
            match,
            data={
                "home_score": 2,
                "away_score": 1,
                "status": "FINISHED",
            },
            partial=True,
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

        serializer.save()
        match.refresh_from_db()

        self.assertEqual(match.home_score, 2)
        self.assertEqual(match.away_score, 1)
        self.assertEqual(match.status, "FINISHED")



from competitions.standings import (
    calculate_standings,
    calculate_group_standings,
)


class GroupStandingsCalculationTests(GroupTestBase):

    def setUp(self):
        super().setUp()

        self.create_entry(self.liverpool, self.group_a)
        self.create_entry(self.arsenal, self.group_a)
        self.create_entry(self.man_city, self.group_b)
        self.create_entry(self.chelsea, self.group_b)

    def create_finished_match(
        self,
        home,
        away,
        home_score,
        away_score,
    ):
        return Match.objects.create(
            league=self.league,
            season=self.season,
            home_club=home,
            away_club=away,
            home_score=home_score,
            away_score=away_score,
            kickoff=timezone.now(),
            status="FINISHED",
        )

    def test_group_standings_without_matches(self):
        table = calculate_standings(
            self.season,
            group=self.group_a,
        )

        self.assertEqual(len(table), 2)

        for row in table:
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

        self.assertEqual(
            [row["position"] for row in table],
            [1, 2],
        )

    def test_group_standings_with_completed_match(self):
        self.create_finished_match(
            self.liverpool,
            self.arsenal,
            3,
            1,
        )

        table = calculate_standings(
            self.season,
            group=self.group_a,
        )

        leader = table[0]
        runner_up = table[1]

        self.assertEqual(
            leader["club_id"],
            self.liverpool.id,
        )
        self.assertEqual(leader["position"], 1)
        self.assertEqual(leader["played"], 1)
        self.assertEqual(leader["won"], 1)
        self.assertEqual(leader["drawn"], 0)
        self.assertEqual(leader["lost"], 0)
        self.assertEqual(leader["goals_for"], 3)
        self.assertEqual(leader["goals_against"], 1)
        self.assertEqual(leader["goal_difference"], 2)
        self.assertEqual(leader["points"], 3)

        self.assertEqual(
            runner_up["club_id"],
            self.arsenal.id,
        )
        self.assertEqual(runner_up["position"], 2)
        self.assertEqual(runner_up["played"], 1)
        self.assertEqual(runner_up["lost"], 1)
        self.assertEqual(runner_up["goal_difference"], -2)
        self.assertEqual(runner_up["points"], 0)

    def test_group_membership_isolation(self):
        self.create_finished_match(
            self.man_city,
            self.chelsea,
            4,
            0,
        )

        table = calculate_standings(
            self.season,
            group=self.group_a,
        )

        club_ids = {
            row["club_id"] for row in table
        }

        self.assertEqual(
            club_ids,
            {self.liverpool.id, self.arsenal.id},
        )

        for row in table:
            self.assertEqual(row["played"], 0)
            self.assertEqual(row["points"], 0)

    def test_multiple_group_standings(self):
        self.create_finished_match(
            self.liverpool,
            self.arsenal,
            2,
            0,
        )

        self.create_finished_match(
            self.man_city,
            self.chelsea,
            3,
            1,
        )

        groups = calculate_group_standings(
            self.season
        )

        self.assertEqual(len(groups), 2)

        self.assertEqual(
            groups[0]["group_id"],
            self.group_a.id,
        )
        self.assertEqual(
            groups[0]["group_name"],
            "Group A",
        )

        self.assertEqual(
            groups[1]["group_id"],
            self.group_b.id,
        )
        self.assertEqual(
            groups[1]["group_name"],
            "Group B",
        )

        table_a = groups[0]["standings"]
        table_b = groups[1]["standings"]

        self.assertEqual(len(table_a), 2)
        self.assertEqual(len(table_b), 2)

        self.assertEqual(
            table_a[0]["club_id"],
            self.liverpool.id,
        )
        self.assertEqual(
            table_b[0]["club_id"],
            self.man_city.id,
        )

        for table in (table_a, table_b):
            self.assertEqual(
                [row["position"] for row in table],
                [1, 2],
            )
            self.assertEqual(table[0]["points"], 3)
            self.assertEqual(table[1]["points"], 0)

    def test_empty_group_standings(self):
        empty_group = CompetitionGroup.objects.create(
            season=self.season,
            name="Group C",
        )

        table = calculate_standings(
            self.season,
            group=empty_group,
        )

        self.assertEqual(table, [])

        groups = calculate_group_standings(
            self.season
        )

        self.assertEqual(len(groups), 3)
        self.assertEqual(
            groups[2]["group_id"],
            empty_group.id,
        )
        self.assertEqual(
            groups[2]["standings"],
            [],
        )

    def test_reject_group_from_different_season(self):
        with self.assertRaisesMessage(
            ValueError,
            "The group must belong to the selected season.",
        ):
            calculate_standings(
                self.season,
                group=self.previous_group,
            )



class GroupStandingsFilteringTests(GroupTestBase):

    def setUp(self):
        super().setUp()

        self.create_entry(self.liverpool, self.group_a)
        self.create_entry(self.arsenal, self.group_a)
        self.create_entry(self.man_city, self.group_b)
        self.create_entry(self.chelsea, self.group_b)

    def create_result(
        self,
        home,
        away,
        status="FINISHED",
        **kwargs,
    ):
        return Match.objects.create(
            league=self.league,
            season=self.season,
            home_club=home,
            away_club=away,
            home_score=3,
            away_score=0,
            kickoff=timezone.now(),
            status=status,
            **kwargs,
        )

    def test_exclude_knockout_fixtures(self):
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
        )

        self.create_result(
            self.liverpool,
            self.arsenal,
            knockout_tie=knockout_tie,
            leg=1,
        )

        table = calculate_standings(
            self.season,
            group=self.group_a,
        )

        for row in table:
            self.assertEqual(row["played"], 0)
            self.assertEqual(row["points"], 0)

    def test_exclude_unfinished_fixtures(self):
        for status in (
            "SCHEDULED",
            "LIVE",
            "POSTPONED",
            "CANCELLED",
        ):
            self.create_result(
                self.liverpool,
                self.arsenal,
                status=status,
            )

        table = calculate_standings(
            self.season,
            group=self.group_a,
        )

        for row in table:
            self.assertEqual(row["played"], 0)
            self.assertEqual(row["points"], 0)

    def test_exclude_invalid_cross_group_fixtures(self):
        self.create_result(
            self.liverpool,
            self.chelsea,
        )

        groups = calculate_group_standings(self.season)

        for group in groups:
            for row in group["standings"]:
                self.assertEqual(row["played"], 0)
                self.assertEqual(row["points"], 0)

    def test_exclude_unassigned_clubs(self):
        everton = self.create_club("Everton", "EVE")
        self.create_entry(everton)

        self.create_result(
            self.liverpool,
            everton,
        )

        table = calculate_standings(
            self.season,
            group=self.group_a,
        )

        self.assertEqual(len(table), 2)

        self.assertNotIn(
            everton.id,
            [row["club_id"] for row in table],
        )

        for row in table:
            self.assertEqual(row["played"], 0)
            self.assertEqual(row["points"], 0)

    def test_season_without_groups(self):
        season = Season.objects.create(
            competition=self.competition,
            name="2027/28",
            start_date=date(2027, 8, 1),
            end_date=date(2028, 5, 31),
        )

        self.assertEqual(
            calculate_group_standings(season),
            [],
        )



from rest_framework.test import APIClient
from django.urls import reverse


class CompetitionGroupAPITests(GroupTestBase):

    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.list_url = reverse("competition-group-list")

    def detail_url(self, group):
        return reverse(
            "competition-group-detail",
            kwargs={"pk": group.id},
        )

    def test_list_groups(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 3)

    def test_create_group(self):
        response = self.client.post(
            self.list_url,
            {
                "name": "Group C",
                "season": self.season.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            CompetitionGroup.objects.filter(
                season=self.season,
                name="Group C",
            ).exists()
        )

    def test_retrieve_group(self):
        response = self.client.get(
            self.detail_url(self.group_a)
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], self.group_a.id)
        self.assertEqual(response.data["name"], "Group A")
        self.assertEqual(
            response.data["season"],
            self.season.id,
        )

    def test_update_group_name(self):
        response = self.client.patch(
            self.detail_url(self.group_a),
            {"name": "Group A Updated"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.group_a.refresh_from_db()

        self.assertEqual(
            self.group_a.name,
            "Group A Updated",
        )
        self.assertEqual(
            self.group_a.season_id,
            self.season.id,
        )

    def test_delete_empty_group(self):
        group_id = self.group_a.id

        response = self.client.delete(
            self.detail_url(self.group_a)
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            CompetitionGroup.objects.filter(
                id=group_id
            ).exists()
        )

    def test_retrieve_nonexistent_group(self):
        response = self.client.get(
            reverse(
                "competition-group-detail",
                kwargs={"pk": 999999},
            )
        )

        self.assertEqual(response.status_code, 404)



class CompetitionGroupValidationAPITests(GroupTestBase):

    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.list_url = reverse("competition-group-list")

    def detail_url(self, group):
        return reverse(
            "competition-group-detail",
            kwargs={"pk": group.id},
        )

    def test_reject_duplicate_group_name(self):
        response = self.client.post(
            self.list_url,
            {
                "name": "Group A",
                "season": self.season.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            CompetitionGroup.objects.filter(
                season=self.season,
                name="Group A",
            ).count(),
            1,
        )

    def test_allow_same_name_in_different_seasons(self):
        response = self.client.post(
            self.list_url,
            {
                "name": "Group B",
                "season": self.previous_season.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_reject_group_season_reassignment(self):
        response = self.client.patch(
            self.detail_url(self.group_b),
            {"season": self.previous_season.id},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("season", response.data)

        self.group_b.refresh_from_db()

        self.assertEqual(
            self.group_b.season_id,
            self.season.id,
        )

    def test_reject_deletion_of_occupied_group(self):
        entry = self.create_entry(
            self.liverpool,
            self.group_a,
        )

        response = self.client.delete(
            self.detail_url(self.group_a)
        )

        self.assertEqual(response.status_code, 400)

        self.assertTrue(
            CompetitionGroup.objects.filter(
                id=self.group_a.id
            ).exists()
        )

        entry.refresh_from_db()

        self.assertEqual(
            entry.group_id,
            self.group_a.id,
        )

    def test_reject_groups_after_regular_fixtures(self):
        self.group_a.delete()
        self.group_b.delete()

        self.create_entry(self.liverpool)
        self.create_entry(self.arsenal)

        self.create_match(
            self.liverpool,
            self.arsenal,
        )

        response = self.client.post(
            self.list_url,
            {
                "name": "Group A",
                "season": self.season.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("season", response.data)

        self.assertFalse(
            self.season.groups.exists()
        )

    def test_filter_groups_by_season(self):
        response = self.client.get(
            self.list_url,
            {"season": self.season.id},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            {group["id"] for group in response.data},
            {self.group_a.id, self.group_b.id},
        )

    def test_filter_groups_by_competition(self):
        other_competition = Competition.objects.create(
            name="FA Cup",
            competition_type="DOMESTIC_CUP",
        )

        other_season = Season.objects.create(
            competition=other_competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
        )

        CompetitionGroup.objects.create(
            season=other_season,
            name="Group A",
        )

        response = self.client.get(
            self.list_url,
            {"competition": self.competition.id},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            {group["id"] for group in response.data},
            {
                self.group_a.id,
                self.group_b.id,
                self.previous_group.id,
            },
        )



class GroupStandingsAPITests(GroupTestBase):

    def setUp(self):
        super().setUp()
        self.client = APIClient()

        self.url = reverse(
            "season-group-standings",
            kwargs={"pk": self.season.id},
        )

        self.create_entry(self.liverpool, self.group_a)
        self.create_entry(self.arsenal, self.group_a)
        self.create_entry(self.man_city, self.group_b)
        self.create_entry(self.chelsea, self.group_b)

    def create_result(self, home, away, home_score, away_score):
        return Match.objects.create(
            league=self.league,
            season=self.season,
            home_club=home,
            away_club=away,
            kickoff=timezone.now(),
            status="FINISHED",
            home_score=home_score,
            away_score=away_score,
        )

    def test_group_standings_success(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["groups"]), 2)

    def test_group_standings_metadata(self):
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

    def test_group_order_and_identifiers(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        groups = response.data["groups"]

        self.assertEqual(groups[0]["group_name"], "Group A")
        self.assertEqual(groups[0]["group_id"], self.group_a.id)

        self.assertEqual(groups[1]["group_name"], "Group B")
        self.assertEqual(groups[1]["group_id"], self.group_b.id)

    def test_group_standings_without_matches(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        for group in response.data["groups"]:
            self.assertEqual(len(group["standings"]), 2)

            for club in group["standings"]:
                self.assertEqual(club["played"], 0)
                self.assertEqual(club["points"], 0)
                self.assertEqual(club["goal_difference"], 0)

    def test_group_standings_after_results(self):
        self.create_result(
            self.liverpool,
            self.arsenal,
            3,
            1,
        )

        self.create_result(
            self.man_city,
            self.chelsea,
            1,
            2,
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        group_a = response.data["groups"][0]["standings"]
        group_b = response.data["groups"][1]["standings"]

        self.assertEqual(group_a[0]["club_id"], self.liverpool.id)
        self.assertEqual(group_a[0]["position"], 1)
        self.assertEqual(group_a[0]["played"], 1)
        self.assertEqual(group_a[0]["won"], 1)
        self.assertEqual(group_a[0]["points"], 3)
        self.assertEqual(group_a[0]["goals_for"], 3)
        self.assertEqual(group_a[0]["goals_against"], 1)
        self.assertEqual(group_a[0]["goal_difference"], 2)

        self.assertEqual(group_a[1]["club_id"], self.arsenal.id)
        self.assertEqual(group_a[1]["lost"], 1)
        self.assertEqual(group_a[1]["points"], 0)

        self.assertEqual(group_b[0]["club_id"], self.chelsea.id)
        self.assertEqual(group_b[0]["position"], 1)
        self.assertEqual(group_b[0]["points"], 3)
        self.assertEqual(group_b[0]["goal_difference"], 1)

        self.assertEqual(group_b[1]["club_id"], self.man_city.id)
        self.assertEqual(group_b[1]["points"], 0)

    def test_group_membership_isolation(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        group_a = response.data["groups"][0]["standings"]
        group_b = response.data["groups"][1]["standings"]

        self.assertEqual(
            {club["club_id"] for club in group_a},
            {self.liverpool.id, self.arsenal.id},
        )

        self.assertEqual(
            {club["club_id"] for club in group_b},
            {self.man_city.id, self.chelsea.id},
        )

    def test_empty_group_standings(self):
        group_c = CompetitionGroup.objects.create(
            season=self.season,
            name="Group C",
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        empty_group = response.data["groups"][2]

        self.assertEqual(empty_group["group_id"], group_c.id)
        self.assertEqual(empty_group["standings"], [])

    def test_season_without_groups(self):
        self.previous_group.delete()

        url = reverse(
            "season-group-standings",
            kwargs={"pk": self.previous_season.id},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["groups"], [])

    def test_nonexistent_season(self):
        url = reverse(
            "season-group-standings",
            kwargs={"pk": 999999},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)


class CompetitionGroupProtectedDeletionTests(GroupTestBase):

    def setUp(self):
        super().setUp()

        from rest_framework.test import APIClient
        from django.urls import reverse

        self.client = APIClient()

        self.detail_url = reverse(
            "competition-group-detail",
            kwargs={"pk": self.group_a.pk},
        )

    def database_snapshot(self):
        return {
            "competitions": list(
                Competition.objects.order_by("pk").values()
            ),
            "seasons": list(
                Season.objects.order_by("pk").values()
            ),
            "groups": list(
                CompetitionGroup.objects.order_by("pk").values()
            ),
            "entries": list(
                CompetitionEntry.objects.order_by("pk").values()
            ),
            "clubs": list(
                Club.objects.order_by("pk").values()
            ),
            "leagues": list(
                League.objects.order_by("pk").values()
            ),
            "fixtures": list(
                Match.objects.order_by("pk").values()
            ),
            "knockout_rounds": list(
                KnockoutRound.objects.order_by("pk").values()
            ),
            "knockout_ties": list(
                KnockoutTie.objects.order_by("pk").values()
            ),
        }

    def test_protected_group_deletion_returns_bad_request(self):
        from unittest.mock import patch
        from django.db.models.deletion import ProtectedError
        from rest_framework import status

        # Preserve related data in another group.
        self.create_entry(
            self.liverpool,
            self.group_b,
        )

        self.create_entry(
            self.arsenal,
            self.group_b,
        )

        self.create_match(
            self.liverpool,
            self.arsenal,
        )

        # The target group must pass the initial entry check.
        self.assertFalse(
            self.group_a.entries.exists()
        )

        before = self.database_snapshot()

        # Simulate a protected relationship detected
        # during the actual model deletion operation.
        with patch.object(
            CompetitionGroup,
            "delete",
            autospec=True,
            side_effect=ProtectedError(
                "Simulated protected relationship.",
                [],
            ),
        ) as mocked_delete:

            response = self.client.delete(
                self.detail_url
            )

            mocked_delete.assert_called_once()

            deleted_instance = (
                mocked_delete.call_args.args[0]
            )

            self.assertEqual(
                deleted_instance.pk,
                self.group_a.pk,
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertEqual(
            response.data,
            {
                "group": (
                    "A group cannot be deleted while "
                    "it has protected relationships."
                )
            },
        )

        self.assertTrue(
            CompetitionGroup.objects.filter(
                pk=self.group_a.pk,
            ).exists()
        )

        self.assertEqual(
            self.database_snapshot(),
            before,
        )


class CompetitionFirstGroupValidationTests(GroupTestBase):

    def setUp(self):
        super().setUp()

        from rest_framework.test import APIClient
        from django.urls import reverse

        self.client = APIClient()
        self.list_url = reverse(
            "competition-group-list"
        )

        self.new_season = Season.objects.create(
            competition=self.competition,
            name="2027/28",
            start_date=date(2027, 8, 1),
            end_date=date(2028, 5, 31),
        )

        self.payload = {
            "season": self.new_season.pk,
            "name": "Group A",
        }

    def database_snapshot(self):
        return (
            CompetitionGroupProtectedDeletionTests
            .database_snapshot(self)
        )

    def register_participating_clubs(self):
        for club in (
            self.liverpool,
            self.arsenal,
        ):
            CompetitionEntry.objects.create(
                season=self.new_season,
                club=club,
            )

    def assert_first_group_created(self):
        from rest_framework import status

        self.assertFalse(
            self.new_season.groups.exists()
        )

        self.assertFalse(
            Match.objects.filter(
                season=self.new_season,
                knockout_tie__isnull=True,
            ).exists()
        )

        before = self.database_snapshot()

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

        group = CompetitionGroup.objects.get(
            pk=response.data["id"]
        )

        self.assertEqual(
            group.season_id,
            self.new_season.pk,
        )

        self.assertEqual(
            group.name,
            "Group A",
        )

        self.assertEqual(
            response.data,
            {
                "id": group.pk,
                "season": self.new_season.pk,
                "name": "Group A",
            },
        )

        self.assertEqual(
            self.new_season.groups.count(),
            1,
        )

        self.assertFalse(
            group.entries.exists()
        )

        after = self.database_snapshot()

        expected_groups = sorted(
            before["groups"] + [
                {
                    "id": group.pk,
                    "season_id": self.new_season.pk,
                    "name": "Group A",
                }
            ],
            key=lambda record: record["id"],
        )

        self.assertEqual(
            after["groups"],
            expected_groups,
        )

        for key in before:
            if key != "groups":
                self.assertEqual(
                    after[key],
                    before[key],
                    f"Unexpected changes to {key}",
                )

        return group

    def test_allow_first_group_without_fixtures(self):
        self.register_participating_clubs()

        self.assertFalse(
            Match.objects.filter(
                season=self.new_season,
            ).exists()
        )

        self.assert_first_group_created()

    def test_allow_first_group_with_only_knockout_fixtures(
        self,
    ):
        self.register_participating_clubs()

        knockout_round = KnockoutRound.objects.create(
            season=self.new_season,
            name="ROUND_OF_16",
            order=1,
            tie_format="SINGLE_LEG",
        )

        knockout_tie = KnockoutTie.objects.create(
            knockout_round=knockout_round,
            home_club=self.liverpool,
            away_club=self.arsenal,
        )

        fixture = Match.objects.create(
            league=None,
            season=self.new_season,
            knockout_tie=knockout_tie,
            home_club=self.liverpool,
            away_club=self.arsenal,
            kickoff="2028-02-16T20:00:00Z",
            status="SCHEDULED",
            leg=1,
        )

        self.assertEqual(
            Match.objects.filter(
                season=self.new_season,
            ).count(),
            1,
        )

        self.assert_first_group_created()

        fixture.refresh_from_db()
        knockout_tie.refresh_from_db()

        self.assertEqual(
            fixture.knockout_tie_id,
            knockout_tie.pk,
        )

        self.assertEqual(fixture.leg, 1)

        self.assertFalse(
            knockout_tie.is_completed
        )

        self.assertIsNone(
            knockout_tie.winner_id
        )


class CompetitionGroupStringRepresentationTests(GroupTestBase):

    def test_competition_group_string_representation(self):
        group = CompetitionGroup.objects.get(
            pk=self.group_a.pk,
        )

        self.assertEqual(
            str(group),
            "Champions League - 2026/27 - Group A",
        )
