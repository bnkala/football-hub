"""Verify database preservation during unauthorized football operations."""

from config.tests.authorization_helpers import (
    DatabaseSnapshotMixin,
    KnockoutProgressionMixin,
    ResourceMutationMixin,
)
from config.tests.test_permissions import (
    WriteRejectionTestBase,
)


class UnauthorizedOperationTestBase(
    DatabaseSnapshotMixin,
    ResourceMutationMixin,
    KnockoutProgressionMixin,
    WriteRejectionTestBase,
):
    """Shared fixtures for unauthorized mutation integrity tests."""

class DatabaseSnapshotTests(UnauthorizedOperationTestBase):
    """Verify the database snapshot testing infrastructure."""

    def test_snapshot_includes_all_football_models(self):
        from django.apps import apps

        football_apps = {
            "leagues",
            "clubs",
            "players",
            "managers",
            "stadiums",
            "fixtures",
            "competitions",
        }

        expected = {
            model._meta.label
            for model in apps.get_models()
            if model._meta.app_label in football_apps
        }

        snapshot = self.capture_database_snapshot()

        self.assertEqual(len(snapshot), 12)
        self.assertEqual(set(snapshot), expected)

        for label, records in snapshot.items():
            with self.subTest(model=label):
                self.assertTrue(
                    records,
                    f"Missing fixture records: {label}",
                )

                model = apps.get_model(label)

                expected_fields = {
                    field.attname
                    for field in model._meta.concrete_fields
                }

                for record in records:
                    self.assertEqual(
                        set(record),
                        expected_fields,
                    )

    def test_snapshot_is_stable_without_mutations(self):
        before = self.capture_database_snapshot()
        after = self.capture_database_snapshot()

        self.assertEqual(before, after)
        self.assert_database_unchanged(before)

    def test_snapshot_detects_record_creation(self):
        from leagues.models import League

        before = self.capture_database_snapshot()

        League.objects.create(
            name="Snapshot Test League",
            country="Germany",
            code="SNAPSHOT",
        )

        after = self.capture_database_snapshot()

        self.assertNotEqual(before, after)

        self.assertEqual(
            len(after["leagues.League"]),
            len(before["leagues.League"]) + 1,
        )

    def test_snapshot_detects_field_update(self):
        before = self.capture_database_snapshot()

        self.league.name = "Modified Snapshot League"
        self.league.save(update_fields=["name"])

        after = self.capture_database_snapshot()

        self.assertNotEqual(
            before["leagues.League"],
            after["leagues.League"],
        )

        self.assertEqual(
            len(before["leagues.League"]),
            len(after["leagues.League"]),
        )

        record = next(
            row
            for row in after["leagues.League"]
            if row["id"] == self.league.pk
        )

        self.assertEqual(
            record["name"],
            "Modified Snapshot League",
        )

    def test_snapshot_detects_record_deletion(self):
        from leagues.models import League

        disposable = League.objects.create(
            name="Disposable Snapshot League",
            country="Germany",
            code="DISPOSABLE",
        )

        record_id = disposable.pk

        before = self.capture_database_snapshot()

        disposable.delete()

        after = self.capture_database_snapshot()

        self.assertNotEqual(before, after)

        self.assertEqual(
            len(after["leagues.League"]),
            len(before["leagues.League"]) - 1,
        )

        self.assertFalse(
            any(
                row["id"] == record_id
                for row in after["leagues.League"]
            )
        )

    def test_snapshot_detects_relationship_change(self):
        from fixtures.models import Match

        before = self.capture_database_snapshot()

        Match.objects.filter(
            pk=self.fixture.pk
        ).update(league=None)

        after = self.capture_database_snapshot()

        self.assertNotEqual(
            before["fixtures.Match"],
            after["fixtures.Match"],
        )

        before_record = next(
            row
            for row in before["fixtures.Match"]
            if row["id"] == self.fixture.pk
        )

        after_record = next(
            row
            for row in after["fixtures.Match"]
            if row["id"] == self.fixture.pk
        )

        self.assertEqual(
            before_record["league_id"],
            self.league.pk,
        )

        self.assertIsNone(
            after_record["league_id"]
        )

        self.assertEqual(
            len(before["fixtures.Match"]),
            len(after["fixtures.Match"]),
        )

class UnauthorizedCreationTests(UnauthorizedOperationTestBase):
    """Verify rejected creation requests preserve football data."""

    def assert_creation_rejected(self, expected_status):
        """Submit valid creation payloads without write permission."""

        self.assertEqual(
            len(self.writable_resources),
            10,
        )

        for basename in self.writable_resources:
            with self.subTest(resource=basename):
                create_payload, _ = self.resource_payload(
                    basename
                )

                self.assertTrue(create_payload)

                model = type(self.resources[basename])

                original_count = model._base_manager.count()

                response = self.assert_rejected_without_mutation(
                    method="POST",
                    url=self.list_url(basename),
                    expected_status=expected_status,
                    payload=create_payload,
                )

                self.assertIn("detail", response.data)

                self.assertEqual(
                    model._base_manager.count(),
                    original_count,
                    f"Unauthorized creation detected: {basename}",
                )

    def test_anonymous_creation_preserves_database(self):
        self.clear_authentication()

        self.assert_creation_rejected(
            expected_status=401,
        )

    def test_regular_user_creation_preserves_database(self):
        self.authenticate_as(self.regular_user)

        self.assert_creation_rejected(
            expected_status=403,
        )

class UnauthorizedFullUpdateTests(UnauthorizedOperationTestBase):
    """Verify rejected PUT requests preserve football data."""

    def assert_full_update_rejected(self, expected_status):
        """Submit valid replacement payloads without write permission."""

        self.assertEqual(
            len(self.writable_resources),
            10,
        )

        for basename in self.writable_resources:
            with self.subTest(resource=basename):
                create_payload, changes = self.resource_payload(
                    basename
                )

                model = type(self.resources[basename])

                instance = self.create_disposable_record(
                    model,
                    create_payload,
                )

                original_id = instance.pk

                replacement_payload = {
                    **create_payload,
                    **changes,
                }

                self.assertTrue(changes)

                self.assertNotEqual(
                    replacement_payload,
                    create_payload,
                )

                self.assert_persisted_fields(
                    instance,
                    create_payload,
                )

                original_count = model._base_manager.count()

                from django.urls import reverse

                url = reverse(
                    f"{basename}-detail",
                    kwargs={"pk": original_id},
                )

                response = self.assert_rejected_without_mutation(
                    method="PUT",
                    url=url,
                    expected_status=expected_status,
                    payload=replacement_payload,
                )

                self.assertIn("detail", response.data)

                self.assertTrue(
                    model._base_manager.filter(
                        pk=original_id
                    ).exists()
                )

                self.assertEqual(
                    model._base_manager.count(),
                    original_count,
                )

                self.assert_persisted_fields(
                    instance,
                    create_payload,
                )

    def test_anonymous_full_update_preserves_database(self):
        self.clear_authentication()

        self.assert_full_update_rejected(
            expected_status=401,
        )

    def test_regular_user_full_update_preserves_database(self):
        self.authenticate_as(self.regular_user)

        self.assert_full_update_rejected(
            expected_status=403,
        )

class UnauthorizedPartialUpdateTests(UnauthorizedOperationTestBase):
    """Verify rejected PATCH requests preserve football data."""

    def assert_partial_update_rejected(self, expected_status):
        """Submit valid partial updates without write permission."""

        from django.urls import reverse

        self.assertEqual(
            len(self.writable_resources),
            10,
        )

        for basename in self.writable_resources:
            with self.subTest(resource=basename):
                create_payload, changes = self.resource_payload(
                    basename
                )

                model = type(self.resources[basename])

                instance = self.create_disposable_record(
                    model,
                    create_payload,
                )

                original_id = instance.pk

                self.assertTrue(changes)

                self.assertTrue(
                    set(changes).issubset(create_payload)
                )

                self.assertLess(
                    len(changes),
                    len(create_payload),
                )

                self.assertNotEqual(
                    {**create_payload, **changes},
                    create_payload,
                )

                self.assert_persisted_fields(
                    instance,
                    create_payload,
                )

                original_count = model._base_manager.count()

                url = reverse(
                    f"{basename}-detail",
                    kwargs={"pk": original_id},
                )

                response = self.assert_rejected_without_mutation(
                    method="PATCH",
                    url=url,
                    expected_status=expected_status,
                    payload=changes,
                )

                self.assertIn("detail", response.data)

                self.assertTrue(
                    model._base_manager.filter(
                        pk=original_id
                    ).exists()
                )

                self.assertEqual(
                    model._base_manager.count(),
                    original_count,
                )

                self.assert_persisted_fields(
                    instance,
                    create_payload,
                )

    def test_anonymous_partial_update_preserves_database(self):
        self.clear_authentication()

        self.assert_partial_update_rejected(
            expected_status=401,
        )

    def test_regular_user_partial_update_preserves_database(self):
        self.authenticate_as(self.regular_user)

        self.assert_partial_update_rejected(
            expected_status=403,
        )

class UnauthorizedDeletionTests(UnauthorizedOperationTestBase):
    """Verify rejected DELETE requests preserve football data."""

    def assert_deletion_rejected(self, expected_status):
        """Attempt to delete existing records without write permission."""

        from django.urls import reverse

        self.assertEqual(
            len(self.writable_resources),
            10,
        )

        for basename in self.writable_resources:
            with self.subTest(resource=basename):
                create_payload, _ = self.resource_payload(
                    basename
                )

                model = type(self.resources[basename])

                instance = self.create_disposable_record(
                    model,
                    create_payload,
                )

                original_id = instance.pk

                self.assertTrue(
                    model._base_manager.filter(
                        pk=original_id
                    ).exists()
                )

                self.assert_persisted_fields(
                    instance,
                    create_payload,
                )

                original_count = model._base_manager.count()

                url = reverse(
                    f"{basename}-detail",
                    kwargs={"pk": original_id},
                )

                response = self.assert_rejected_without_mutation(
                    method="DELETE",
                    url=url,
                    expected_status=expected_status,
                )

                self.assertIn("detail", response.data)

                self.assertTrue(
                    model._base_manager.filter(
                        pk=original_id
                    ).exists(),
                    f"Unauthorized deletion detected: {basename}",
                )

                self.assertEqual(
                    model._base_manager.count(),
                    original_count,
                )

                self.assert_persisted_fields(
                    instance,
                    create_payload,
                )

    def test_anonymous_deletion_preserves_database(self):
        self.clear_authentication()

        self.assert_deletion_rejected(
            expected_status=401,
        )

    def test_regular_user_deletion_preserves_database(self):
        self.authenticate_as(self.regular_user)

        self.assert_deletion_rejected(
            expected_status=403,
        )

class RelatedRecordIntegrityTests(UnauthorizedOperationTestBase):
    """Verify unauthorized operations preserve related football records."""

    def assert_dependency_heavy_deletion_rejected(
        self, expected_status
    ):
        """Protect existing records with established dependencies."""

        from django.urls import reverse
        from clubs.models import Club
        from players.models import Player
        from managers.models import Manager
        from stadiums.models import Stadium
        from fixtures.models import Match
        from competitions.models import (
            Season,
            CompetitionEntry,
        )

        self.assertTrue(
            Club.objects.filter(
                league=self.league
            ).exists()
        )

        self.assertTrue(
            Player.objects.filter(
                club=self.liverpool
            ).exists()
        )

        self.assertTrue(
            Manager.objects.filter(
                club=self.liverpool
            ).exists()
        )

        self.assertTrue(
            Stadium.objects.filter(
                club=self.liverpool
            ).exists()
        )

        self.assertTrue(
            Match.objects.filter(
                season=self.season
            ).exists()
        )

        self.assertTrue(
            Season.objects.filter(
                competition=self.competition
            ).exists()
        )

        self.assertTrue(
            CompetitionEntry.objects.filter(
                group=self.group
            ).exists()
        )

        targets = (
            ("league", self.league),
            ("club", self.liverpool),
            ("competition", self.competition),
            ("season", self.season),
            ("season", self.cup_season),
            ("competition-group", self.group),
        )

        self.assertEqual(len(targets), 6)

        for basename, instance in targets:
            with self.subTest(
                resource=basename,
                record_id=instance.pk,
            ):
                model = type(instance)
                original_id = instance.pk

                url = reverse(
                    f"{basename}-detail",
                    kwargs={"pk": original_id},
                )

                response = self.assert_rejected_without_mutation(
                    method="DELETE",
                    url=url,
                    expected_status=expected_status,
                )

                self.assertIn("detail", response.data)

                self.assertTrue(
                    model._base_manager.filter(
                        pk=original_id
                    ).exists()
                )

    def assert_relationship_reassignment_rejected(
        self, expected_status
    ):
        """Protect existing foreign key assignments."""

        from django.urls import reverse
        from leagues.models import League

        alternate_league = League.objects.create(
            name="Bundesliga",
            country="Germany",
            code="BUNDESLIGA",
            founded=1963,
        )

        targets = (
            (
                "club",
                self.liverpool,
                "league",
                alternate_league.pk,
            ),
            (
                "player",
                self.player,
                "club",
                self.chelsea.pk,
            ),
            (
                "manager",
                self.manager,
                "club",
                self.chelsea.pk,
            ),
            (
                "stadium",
                self.stadium,
                "club",
                self.chelsea.pk,
            ),
            (
                "competition-entry",
                self.entry,
                "club",
                self.chelsea.pk,
            ),
            (
                "competition-entry",
                self.entry,
                "season",
                self.cup_season.pk,
            ),
        )

        self.assertEqual(len(targets), 6)

        for basename, instance, field, new_id in targets:
            with self.subTest(
                resource=basename,
                field=field,
            ):
                instance.refresh_from_db()

                field_name = instance._meta.get_field(
                    field
                ).attname

                original_id = getattr(
                    instance,
                    field_name,
                )

                self.assertNotEqual(
                    original_id,
                    new_id,
                )

                url = reverse(
                    f"{basename}-detail",
                    kwargs={"pk": instance.pk},
                )

                response = self.assert_rejected_without_mutation(
                    method="PATCH",
                    url=url,
                    expected_status=expected_status,
                    payload={field: new_id},
                )

                self.assertIn("detail", response.data)

                instance.refresh_from_db()

                self.assertEqual(
                    getattr(instance, field_name),
                    original_id,
                )

    def assert_fixture_relationship_clearing_rejected(
        self, expected_status
    ):
        """Prevent unauthorized clearing of nullable relationships."""

        from django.urls import reverse

        self.fixture.refresh_from_db()

        original_league_id = self.fixture.league_id

        self.assertIsNotNone(original_league_id)

        url = reverse(
            "fixture-detail",
            kwargs={"pk": self.fixture.pk},
        )

        response = self.assert_rejected_without_mutation(
            method="PATCH",
            url=url,
            expected_status=expected_status,
            payload={"league": None},
        )

        self.assertIn("detail", response.data)

        self.fixture.refresh_from_db()

        self.assertEqual(
            self.fixture.league_id,
            original_league_id,
        )

    def test_anonymous_dependency_heavy_deletion(self):
        self.clear_authentication()

        self.assert_dependency_heavy_deletion_rejected(
            expected_status=401,
        )

    def test_regular_user_dependency_heavy_deletion(self):
        self.authenticate_as(self.regular_user)

        self.assert_dependency_heavy_deletion_rejected(
            expected_status=403,
        )

    def test_anonymous_relationship_reassignment(self):
        self.clear_authentication()

        self.assert_relationship_reassignment_rejected(
            expected_status=401,
        )

    def test_regular_user_relationship_reassignment(self):
        self.authenticate_as(self.regular_user)

        self.assert_relationship_reassignment_rejected(
            expected_status=403,
        )

    def test_anonymous_fixture_relationship_clearing(self):
        self.clear_authentication()

        self.assert_fixture_relationship_clearing_rejected(
            expected_status=401,
        )

    def test_regular_user_fixture_relationship_clearing(self):
        self.authenticate_as(self.regular_user)

        self.assert_fixture_relationship_clearing_rejected(
            expected_status=403,
        )

class KnockoutProgressionIntegrityTests(
    UnauthorizedOperationTestBase
):
    """Verify unauthorized progression preserves knockout data."""

    def assert_knockout_progression_rejected(
        self,
        expected_status,
        completed,
    ):
        """Reject progression without changing persisted football data."""

        from django.urls import reverse
        from competitions.models import (
            KnockoutRound,
            KnockoutTie,
        )
        from fixtures.models import Match

        next_round = self.prepare_progression(
            completed=completed,
        )

        current_ties = KnockoutTie.objects.filter(
            knockout_round=self.knockout_round
        )

        self.assertTrue(current_ties.exists())

        if completed:
            self.assertGreaterEqual(
                current_ties.count(),
                2,
            )

            self.assertFalse(
                current_ties.filter(
                    is_completed=False
                ).exists()
            )

            self.assertFalse(
                current_ties.filter(
                    winner__isnull=True
                ).exists()
            )
        else:
            self.assertTrue(
                current_ties.filter(
                    is_completed=False
                ).exists()
            )

        self.assertFalse(
            KnockoutTie.objects.filter(
                knockout_round=next_round
            ).exists()
        )

        original_round_count = KnockoutRound.objects.count()
        original_tie_count = KnockoutTie.objects.count()
        original_fixture_count = Match.objects.count()

        url = reverse(
            "knockout-round-progress",
            kwargs={"pk": self.knockout_round.pk},
        )

        response = self.assert_rejected_without_mutation(
            method="POST",
            url=url,
            expected_status=expected_status,
            payload={},
        )

        self.assertIn("detail", response.data)

        self.assertEqual(
            KnockoutRound.objects.count(),
            original_round_count,
        )

        self.assertEqual(
            KnockoutTie.objects.count(),
            original_tie_count,
        )

        self.assertEqual(
            Match.objects.count(),
            original_fixture_count,
        )

        self.assertFalse(
            KnockoutTie.objects.filter(
                knockout_round=next_round
            ).exists()
        )

        self.assertFalse(
            Match.objects.filter(
                knockout_tie__knockout_round=next_round
            ).exists()
        )

    def test_anonymous_eligible_progression_preserves_database(
        self
    ):
        self.clear_authentication()

        self.assert_knockout_progression_rejected(
            expected_status=401,
            completed=True,
        )

    def test_regular_user_eligible_progression_preserves_database(
        self
    ):
        self.authenticate_as(self.regular_user)

        self.assert_knockout_progression_rejected(
            expected_status=403,
            completed=True,
        )

    def test_anonymous_incomplete_progression_preserves_database(
        self
    ):
        self.clear_authentication()

        self.assert_knockout_progression_rejected(
            expected_status=401,
            completed=False,
        )

    def test_regular_user_incomplete_progression_preserves_database(
        self
    ):
        self.authenticate_as(self.regular_user)

        self.assert_knockout_progression_rejected(
            expected_status=403,
            completed=False,
        )

class InvalidCredentialIntegrityTests(
    UnauthorizedOperationTestBase
):
    """Verify invalid credentials cannot mutate football data."""

    def assert_invalid_credentials_preserve_database(
        self,
        token,
    ):
        """Exercise standard mutations and knockout progression."""

        from django.urls import reverse
        from leagues.models import League
        from competitions.models import KnockoutTie
        from fixtures.models import Match

        self.clear_authentication()

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token}"
        )

        create_payload, changes = self.resource_payload(
            "league"
        )

        # Attempt creation before preparing the update target.
        response = self.assert_rejected_without_mutation(
            method="POST",
            url=self.list_url("league"),
            expected_status=401,
            payload=create_payload,
        )

        self.assertIn("detail", response.data)

        self.assertFalse(
            League.objects.filter(
                code=create_payload["code"]
            ).exists()
        )

        # Prepare an existing disposable record.
        instance = self.create_disposable_record(
            League,
            create_payload,
        )

        original_id = instance.pk

        detail_url = reverse(
            "league-detail",
            kwargs={"pk": original_id},
        )

        operations = (
            (
                "PUT",
                {**create_payload, **changes},
            ),
            (
                "PATCH",
                changes,
            ),
            (
                "DELETE",
                None,
            ),
        )

        for method, payload in operations:
            with self.subTest(method=method):
                response = self.assert_rejected_without_mutation(
                    method=method,
                    url=detail_url,
                    expected_status=401,
                    payload=payload,
                )

                self.assertIn("detail", response.data)

                self.assertTrue(
                    League.objects.filter(
                        pk=original_id
                    ).exists()
                )

                self.assert_persisted_fields(
                    instance,
                    create_payload,
                )

        # Prepare a knockout round eligible for progression.
        next_round = self.prepare_progression(
            completed=True,
        )

        current_ties = KnockoutTie.objects.filter(
            knockout_round=self.knockout_round
        )

        self.assertGreaterEqual(
            current_ties.count(),
            2,
        )

        self.assertFalse(
            current_ties.filter(
                is_completed=False
            ).exists()
        )

        self.assertFalse(
            current_ties.filter(
                winner__isnull=True
            ).exists()
        )

        self.assertFalse(
            KnockoutTie.objects.filter(
                knockout_round=next_round
            ).exists()
        )

        progression_url = reverse(
            "knockout-round-progress",
            kwargs={"pk": self.knockout_round.pk},
        )

        original_tie_count = KnockoutTie.objects.count()
        original_fixture_count = Match.objects.count()

        response = self.assert_rejected_without_mutation(
            method="POST",
            url=progression_url,
            expected_status=401,
            payload={},
        )

        self.assertIn("detail", response.data)

        self.assertEqual(
            KnockoutTie.objects.count(),
            original_tie_count,
        )

        self.assertEqual(
            Match.objects.count(),
            original_fixture_count,
        )

        self.assertFalse(
            KnockoutTie.objects.filter(
                knockout_round=next_round
            ).exists()
        )

        self.assertFalse(
            Match.objects.filter(
                knockout_tie__knockout_round=next_round
            ).exists()
        )

    def test_malformed_token_preserves_database(self):
        self.assert_invalid_credentials_preserve_database(
            "not-a-valid-jwt"
        )

    def test_expired_staff_token_preserves_database(self):
        from datetime import timedelta
        from django.utils import timezone
        from rest_framework_simplejwt.tokens import AccessToken

        token = AccessToken.for_user(
            self.staff_user
        )

        token.set_exp(
            from_time=timezone.now(),
            lifetime=timedelta(minutes=-5),
        )

        self.assert_invalid_credentials_preserve_database(
            str(token)
        )

    def test_invalid_signature_preserves_database(self):
        from rest_framework_simplejwt.tokens import AccessToken

        token = str(
            AccessToken.for_user(self.staff_user)
        )

        header, payload, signature = token.split(".")

        replacement = (
            "A" if signature[0] != "A" else "B"
        )

        modified_signature = (
            replacement + signature[1:]
        )

        modified_token = ".".join(
            (
                header,
                payload,
                modified_signature,
            )
        )

        self.assertNotEqual(
            modified_token,
            token,
        )

        self.assert_invalid_credentials_preserve_database(
            modified_token
        )

    def test_refresh_token_as_access_preserves_database(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        token = RefreshToken.for_user(
            self.staff_user
        )

        self.assert_invalid_credentials_preserve_database(
            str(token)
        )

    def test_inactive_staff_token_preserves_database(self):
        from rest_framework_simplejwt.tokens import AccessToken

        token = str(
            AccessToken.for_user(self.staff_user)
        )

        self.staff_user.is_active = False

        self.staff_user.save(
            update_fields=["is_active"]
        )

        self.staff_user.refresh_from_db()

        self.assertFalse(
            self.staff_user.is_active
        )

        self.assert_invalid_credentials_preserve_database(
            token
        )

    def test_deleted_staff_token_preserves_database(self):
        from django.contrib.auth import get_user_model
        from rest_framework_simplejwt.tokens import AccessToken

        token = str(
            AccessToken.for_user(self.staff_user)
        )

        original_user_id = self.staff_user.pk

        self.staff_user.delete()

        self.assertFalse(
            get_user_model().objects.filter(
                pk=original_user_id
            ).exists()
        )

        self.assert_invalid_credentials_preserve_database(
            token
        )
