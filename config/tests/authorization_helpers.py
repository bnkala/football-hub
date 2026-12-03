"""Shared helpers for football authorization and integrity tests."""

from datetime import date, timedelta

from clubs.models import Club
from competitions.models import (
    CompetitionEntry,
    KnockoutRound,
    KnockoutTie,
    Season,
)
from fixtures.models import Match


class ResourceMutationMixin:
    """Valid mutation payloads and persistence assertions."""

    def resource_payload(self, basename):
        """Return a valid creation payload and an update payload."""

        if basename == "league":
            return (
                {
                    "name": "Bundesliga",
                    "country": "Germany",
                    "code": "BUNDESLIGA",
                    "founded": 1963,
                },
                {"name": "German Bundesliga"},
            )

        if basename == "club":
            return (
                {
                    "name": "Everton",
                    "short_name": "EVE",
                    "league": self.league.pk,
                    "city": "Liverpool",
                    "founded": 1878,
                    "stadium_name": "Goodison Park",
                },
                {"name": "Everton FC"},
            )

        if basename == "player":
            return (
                {
                    "first_name": "New",
                    "last_name": "Forward",
                    "date_of_birth": "2002-06-15",
                    "nationality": "English",
                    "club": self.arsenal.pk,
                    "position": "FWD",
                    "shirt_number": 9,
                },
                {"shirt_number": 10},
            )

        if basename == "manager":
            return (
                {
                    "first_name": "New",
                    "last_name": "Coach",
                    "nationality": "Spanish",
                    "date_of_birth": "1982-03-26",
                    "appointed_date": "2025-01-01",
                    "club": self.arsenal.pk,
                },
                {"nationality": "German"},
            )

        if basename == "stadium":
            return (
                {
                    "name": "Emirates Stadium",
                    "city": "London",
                    "capacity": 60704,
                    "opened": 2006,
                    "club": self.arsenal.pk,
                },
                {"capacity": 62000},
            )

        if basename == "fixture":
            CompetitionEntry.objects.get_or_create(
                season=self.season,
                club=self.chelsea,
            )

            return (
                {
                    "league": self.league.pk,
                    "season": self.season.pk,
                    "home_club": self.arsenal.pk,
                    "away_club": self.chelsea.pk,
                    "kickoff": (
                        self.fixture.kickoff
                        + timedelta(days=7)
                    ).isoformat(),
                    "status": "SCHEDULED",
                    "matchweek": 2,
                    "home_score": None,
                    "away_score": None,
                    "home_penalties": None,
                    "away_penalties": None,
                    "knockout_tie": None,
                    "leg": None,
                },
                {"matchweek": 3},
            )

        if basename == "competition":
            return (
                {
                    "name": "FA Cup",
                    "country": "England",
                    "confederation": "UEFA",
                    "competition_type": "DOMESTIC_CUP",
                    "founded": 1871,
                },
                {"name": "Football Association Cup"},
            )

        if basename == "season":
            return (
                {
                    "competition": self.competition.pk,
                    "name": "2027/28",
                    "start_date": "2027-08-01",
                    "end_date": "2028-05-31",
                    "is_current": False,
                },
                {"name": "2027-2028"},
            )

        if basename == "competition-entry":
            entry_season = Season.objects.create(
                competition=self.competition,
                name="2028/29",
                start_date=date(2028, 8, 1),
                end_date=date(2029, 5, 31),
                is_current=False,
            )

            return (
                {
                    "season": entry_season.pk,
                    "club": self.chelsea.pk,
                    "group": None,
                },
                {"club": self.arsenal.pk},
            )

        if basename == "competition-group":
            return (
                {
                    "season": self.cup_season.pk,
                    "name": "Group C",
                },
                {"name": "Group C Updated"},
            )

        raise ValueError(
            f"Unsupported resource: {basename}"
        )

    def create_disposable_record(self, model, payload):
        """Create an independent record for mutation testing."""

        fields = {}

        for name, value in payload.items():
            field = model._meta.get_field(name)
            fields[field.attname] = value

        instance = model.objects.create(**fields)
        instance.refresh_from_db()

        return instance

    def assert_persisted_fields(self, instance, payload):
        """Compare submitted values with persisted database values."""

        instance.refresh_from_db()

        for name, expected in payload.items():
            field = instance._meta.get_field(name)

            if field.is_relation:
                actual = getattr(instance, field.attname)
            else:
                actual = getattr(instance, name)
                expected = field.to_python(expected)

            self.assertEqual(
                actual,
                expected,
                f"Incorrect persisted field: {name}",
            )


class KnockoutProgressionMixin:
    """Shared knockout progression preparation and assertions."""

    def prepare_progression(self, completed=True):
        """Prepare an eligible or incomplete knockout round."""

        next_round = KnockoutRound.objects.create(
            season=self.cup_season,
            name="QUARTER_FINAL",
            order=2,
            tie_format="TWO_LEGGED",
        )

        if not completed:
            return next_round

        self.knockout_tie.winner = self.liverpool
        self.knockout_tie.is_completed = True

        self.knockout_tie.save(
            update_fields=["winner", "is_completed"]
        )

        man_city = Club.objects.create(
            name="Manchester City",
            short_name="MCI",
            league=self.league,
            city="Manchester",
            stadium_name="Etihad Stadium",
        )

        KnockoutTie.objects.create(
            knockout_round=self.knockout_round,
            home_club=self.chelsea,
            away_club=man_city,
            winner=self.chelsea,
            is_completed=True,
        )

        return next_round

    def assert_progression_rejected(
        self, expected_status
    ):
        next_round = self.prepare_progression()

        original_ties = KnockoutTie.objects.count()
        original_matches = Match.objects.count()

        response = self.client.post(
            self.progress_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            expected_status,
            response.data,
        )

        self.assertEqual(
            KnockoutTie.objects.count(),
            original_ties,
        )

        self.assertEqual(
            Match.objects.count(),
            original_matches,
        )

        self.assertFalse(
            KnockoutTie.objects.filter(
                knockout_round=next_round
            ).exists()
        )

class DatabaseSnapshotMixin:
    """Capture and compare persisted football database state."""

    football_model_labels = (
        "leagues.League",
        "clubs.Club",
        "players.Player",
        "managers.Manager",
        "stadiums.Stadium",
        "fixtures.Match",
        "competitions.Competition",
        "competitions.Season",
        "competitions.CompetitionEntry",
        "competitions.CompetitionGroup",
        "competitions.KnockoutRound",
        "competitions.KnockoutTie",
    )

    def capture_database_snapshot(self):
        """Capture every concrete field of every football record."""

        from django.apps import apps

        snapshot = {}

        for label in self.football_model_labels:
            model = apps.get_model(label)

            fields = [
                field.attname
                for field in model._meta.concrete_fields
            ]

            snapshot[label] = list(
                model._base_manager
                .order_by("pk")
                .values(*fields)
            )

        return snapshot

    def assert_database_unchanged(self, before):
        """Verify that every football model remains unchanged."""

        after = self.capture_database_snapshot()

        self.assertEqual(
            set(before),
            set(after),
            "Database snapshot model inventory changed.",
        )

        for label in self.football_model_labels:
            with self.subTest(snapshot_model=label):
                self.assertEqual(
                    before[label],
                    after[label],
                    f"Unauthorized database change: {label}",
                )

    def assert_rejected_without_mutation(
        self,
        method,
        url,
        expected_status,
        payload=None,
    ):
        """Execute a rejected request and verify database preservation."""

        before = self.capture_database_snapshot()

        request = getattr(
            self.client,
            method.lower(),
        )

        if method.upper() == "DELETE":
            response = request(url)
        else:
            response = request(
                url,
                payload if payload is not None else {},
                format="json",
            )

        self.assert_database_unchanged(before)

        self.assertEqual(
            response.status_code,
            expected_status,
            response.data,
        )

        return response
