
from datetime import date

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from leagues.models import League
from clubs.models import Club
from managers.models import Manager
from django.db import transaction


class ManagerAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.league = League.objects.create(
            name="Premier League",
            country="England",
            code="EPL",
            founded=1992,
        )

        self.club = Club.objects.create(
            name="Liverpool",
            short_name="LIV",
            league=self.league,
            city="Liverpool",
            founded=1892,
            stadium_name="Anfield",
        )

        self.manager = Manager.objects.create(
            first_name="Test",
            last_name="Manager",
            nationality="Dutch",
            date_of_birth=date(1978, 9, 17),
            appointed_date=date(2024, 6, 1),
            club=self.club,
        )

        self.url = "/api/managers/"
        self.detail_url = f"{self.url}{self.manager.id}/"

    def test_get_managers(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_get_manager_by_id(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["last_name"], "Manager")

    def test_create_manager(self):
        second_club = Club.objects.create(
            name="Arsenal",
            short_name="ARS",
            league=self.league,
            city="London",
            founded=1886,
            stadium_name="Emirates Stadium",
        )

        payload = {
            "first_name": "New",
            "last_name": "Coach",
            "nationality": "Spanish",
            "date_of_birth": "1982-03-26",
            "appointed_date": "2025-01-01",
            "club": second_club.id,
        }

        response = self.client.post(
            self.url, payload, format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertEqual(Manager.objects.count(), 2)

    def test_put_manager(self):
        payload = {
            "first_name": "Updated",
            "last_name": "Manager",
            "nationality": "English",
            "date_of_birth": "1978-09-17",
            "appointed_date": "2024-06-01",
            "club": self.club.id,
        }

        response = self.client.put(
            self.detail_url, payload, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.manager.refresh_from_db()
        self.assertEqual(self.manager.first_name, "Updated")

    def test_patch_manager(self):
        response = self.client.patch(
            self.detail_url,
            {"nationality": "German"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.manager.refresh_from_db()
        self.assertEqual(self.manager.nationality, "German")

    def test_delete_manager(self):
        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(
            Manager.objects.filter(id=self.manager.id).exists()
        )

    def test_invalid_manager(self):
        response = self.client.post(
            self.url,
            {
                "first_name": "",
                "last_name": "",
                "nationality": "English",
                "club": self.club.id,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_manager_club_relationship(self):
        self.assertEqual(self.manager.club, self.club)


class ManagerCRUDTests(TestCase):

    def setUp(self):
        ManagerAPITests.setUp(self)

        self.list_url = self.url
        self.missing_url = f"{self.list_url}999999/"

        self.other_club = Club.objects.create(
            name="Arsenal",
            short_name="ARS",
            league=self.league,
            city="London",
            founded=1886,
            stadium_name="Emirates Stadium",
        )

        self.payload = {
            "first_name": "New",
            "last_name": "Coach",
            "nationality": "Spanish",
            "date_of_birth": "1982-03-26",
            "appointed_date": "2025-01-01",
            "club": self.other_club.pk,
        }

    def manager_snapshot(self):
        return list(
            Manager.objects.order_by("pk").values()
        )

    def assert_manager_fields(self, manager, payload):
        self.assertEqual(
            manager.first_name,
            payload["first_name"],
        )
        self.assertEqual(
            manager.last_name,
            payload["last_name"],
        )
        self.assertEqual(
            manager.nationality,
            payload["nationality"],
        )
        self.assertEqual(
            str(manager.date_of_birth),
            payload["date_of_birth"],
        )
        self.assertEqual(
            manager.appointed_date.isoformat(),
            payload["appointed_date"],
        )
        self.assertEqual(
            manager.club_id,
            payload["club"],
        )

    def test_empty_manager_list(self):
        Manager.objects.all().delete()

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])
        self.assertEqual(Manager.objects.count(), 0)

    def test_list_multiple_managers(self):
        second_manager = Manager.objects.create(
            first_name="Second",
            last_name="Manager",
            nationality="Spanish",
            club=self.other_club,
        )

        original = self.manager_snapshot()

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)

        self.assertCountEqual(
            [item["id"] for item in response.data],
            [self.manager.pk, second_manager.pk],
        )

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def test_retrieve_complete_manager_details(self):
        original = self.manager_snapshot()

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)

        expected = {
            "id": self.manager.pk,
            "first_name": "Test",
            "last_name": "Manager",
            "nationality": "Dutch",
            "date_of_birth": "1978-09-17",
            "appointed_date": "2024-06-01",
            "club": self.club.pk,
        }

        self.assertEqual(dict(response.data), expected)

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def test_create_manager_persists_all_fields(self):
        original = self.manager_snapshot()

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

        manager = Manager.objects.get(
            pk=response.data["id"]
        )

        self.assert_manager_fields(
            manager,
            self.payload,
        )

        self.assertEqual(
            Manager.objects.count(),
            len(original) + 1,
        )

        self.assertEqual(
            list(
                Manager.objects.exclude(pk=manager.pk)
                .order_by("pk")
                .values()
            ),
            original,
        )

    def test_full_manager_update(self):
        original = self.manager_snapshot()

        payload = self.payload.copy()

        response = self.client.put(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.manager.refresh_from_db()

        self.assert_manager_fields(
            self.manager,
            payload,
        )

        self.assertEqual(
            Manager.objects.count(),
            len(original),
        )

        self.assertEqual(
            list(
                Manager.objects.exclude(
                    pk=self.manager.pk
                ).order_by("pk").values()
            ),
            [
                item for item in original
                if item["id"] != self.manager.pk
            ],
        )

    def test_partial_update_preserves_other_fields(self):
        original = self.manager_snapshot()

        expected = [
            {
                **item,
                "nationality": "German",
            }
            if item["id"] == self.manager.pk
            else item
            for item in original
        ]

        response = self.client.patch(
            self.detail_url,
            {"nationality": "German"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            self.manager_snapshot(),
            expected,
        )

    def test_retrieve_nonexistent_manager(self):
        original = self.manager_snapshot()

        response = self.client.get(self.missing_url)

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def test_patch_nonexistent_manager(self):
        original = self.manager_snapshot()

        response = self.client.patch(
            self.missing_url,
            {"nationality": "German"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def test_put_nonexistent_manager(self):
        original = self.manager_snapshot()

        response = self.client.put(
            self.missing_url,
            self.payload,
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def test_delete_nonexistent_manager(self):
        original = self.manager_snapshot()

        response = self.client.delete(
            self.missing_url
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )


class ManagerFieldValidationTests(TestCase):

    def setUp(self):
        ManagerCRUDTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def assert_invalid_creation(self, payload, field):
        original = self.manager_snapshot()

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(field, response.data)

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def assert_valid_creation(self, payload):
        original = self.manager_snapshot()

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

        manager = Manager.objects.get(
            pk=response.data["id"]
        )

        self.assertEqual(
            Manager.objects.count(),
            len(original) + 1,
        )

        self.assertEqual(
            list(
                Manager.objects.exclude(pk=manager.pk)
                .order_by("pk")
                .values()
            ),
            original,
        )

        return manager

    def test_missing_required_fields(self):
        fields = (
            "first_name",
            "last_name",
            "nationality",
            "club",
        )

        for field in fields:
            with self.subTest(field=field):
                payload = self.payload.copy()
                payload.pop(field)

                self.assert_invalid_creation(
                    payload,
                    field,
                )

    def test_null_required_fields(self):
        fields = (
            "first_name",
            "last_name",
            "nationality",
            "club",
        )

        for field in fields:
            with self.subTest(field=field):
                payload = self.payload.copy()
                payload[field] = None

                self.assert_invalid_creation(
                    payload,
                    field,
                )

    def test_empty_required_text_fields(self):
        fields = (
            "first_name",
            "last_name",
            "nationality",
        )

        for field in fields:
            with self.subTest(field=field):
                payload = self.payload.copy()
                payload[field] = ""

                self.assert_invalid_creation(
                    payload,
                    field,
                )

    def test_whitespace_only_text_fields(self):
        fields = (
            "first_name",
            "last_name",
            "nationality",
        )

        for field in fields:
            with self.subTest(field=field):
                payload = self.payload.copy()
                payload[field] = "   "

                self.assert_invalid_creation(
                    payload,
                    field,
                )

    def test_first_name_exceeds_max_length(self):
        payload = self.payload.copy()
        payload["first_name"] = "A" * 101

        self.assert_invalid_creation(
            payload,
            "first_name",
        )

    def test_last_name_exceeds_max_length(self):
        payload = self.payload.copy()
        payload["last_name"] = "B" * 101

        self.assert_invalid_creation(
            payload,
            "last_name",
        )

    def test_nationality_exceeds_max_length(self):
        payload = self.payload.copy()
        payload["nationality"] = "C" * 101

        self.assert_invalid_creation(
            payload,
            "nationality",
        )

    def test_text_fields_at_maximum_length(self):
        payload = self.payload.copy()

        payload.update({
            "first_name": "A" * 100,
            "last_name": "B" * 100,
            "nationality": "C" * 100,
        })

        manager = self.assert_valid_creation(
            payload
        )

        self.assertEqual(
            manager.first_name,
            payload["first_name"],
        )

        self.assertEqual(
            manager.last_name,
            payload["last_name"],
        )

        self.assertEqual(
            manager.nationality,
            payload["nationality"],
        )

    def test_create_without_date_of_birth(self):
        payload = self.payload.copy()
        payload.pop("date_of_birth")

        manager = self.assert_valid_creation(
            payload
        )

        self.assertIsNone(manager.date_of_birth)

    def test_create_with_null_date_of_birth(self):
        payload = self.payload.copy()
        payload["date_of_birth"] = None

        manager = self.assert_valid_creation(
            payload
        )

        self.assertIsNone(manager.date_of_birth)

    def test_create_without_appointed_date(self):
        payload = self.payload.copy()
        payload.pop("appointed_date")

        manager = self.assert_valid_creation(
            payload
        )

        self.assertIsNone(manager.appointed_date)

    def test_create_with_null_appointed_date(self):
        payload = self.payload.copy()
        payload["appointed_date"] = None

        manager = self.assert_valid_creation(
            payload
        )

        self.assertIsNone(manager.appointed_date)

    def test_create_without_both_optional_fields(self):
        payload = self.payload.copy()

        payload.pop("date_of_birth")
        payload.pop("appointed_date")

        manager = self.assert_valid_creation(
            payload
        )

        self.assertIsNone(manager.date_of_birth)
        self.assertIsNone(manager.appointed_date)

    def test_patch_optional_fields_to_null(self):
        original = self.manager_snapshot()

        expected = [
            {
                **item,
                "date_of_birth": None,
                "appointed_date": None,
            }
            if item["id"] == self.manager.pk
            else item
            for item in original
        ]

        response = self.client.patch(
            self.detail_url,
            {
                "date_of_birth": None,
                "appointed_date": None,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.assertEqual(
            self.manager_snapshot(),
            expected,
        )

    def test_incomplete_put_request(self):
        original = self.manager_snapshot()

        response = self.client.put(
            self.detail_url,
            {"first_name": "Updated"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        for field in (
            "last_name",
            "nationality",
            "club",
        ):
            self.assertIn(field, response.data)

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def test_empty_patch_request(self):
        original = self.manager_snapshot()

        response = self.client.patch(
            self.detail_url,
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def test_invalid_patch_preserves_existing_data(self):
        original = self.manager_snapshot()

        response = self.client.patch(
            self.detail_url,
            {
                "first_name": "",
                "nationality": "German",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("first_name", response.data)

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )


class ManagerDateOfBirthTests(TestCase):

    def setUp(self):
        ManagerCRUDTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def future_date(self):
        from datetime import timedelta
        from django.utils import timezone

        return (
            timezone.localdate() + timedelta(days=1)
        ).isoformat()

    def assert_valid_birth_date(self, value):
        original = self.manager_snapshot()

        payload = self.payload.copy()
        payload["date_of_birth"] = value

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

        manager = Manager.objects.get(
            pk=response.data["id"]
        )

        self.assertEqual(
            str(manager.date_of_birth),
            value,
        )

        self.assertEqual(
            response.data["date_of_birth"],
            value,
        )

        self.assertEqual(
            list(
                Manager.objects.exclude(pk=manager.pk)
                .order_by("pk")
                .values()
            ),
            original,
        )

    def assert_invalid_birth_date(self, value):
        original = self.manager_snapshot()

        payload = self.payload.copy()
        payload["date_of_birth"] = value

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(
            "date_of_birth",
            response.data,
        )

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def test_valid_date_of_birth(self):
        self.assert_valid_birth_date(
            "1978-09-17"
        )

    def test_valid_leap_year_birth_date(self):
        self.assert_valid_birth_date(
            "1980-02-29"
        )

    def test_invalid_leap_year_birth_date(self):
        self.assert_invalid_birth_date(
            "1981-02-29"
        )

    def test_invalid_calendar_day(self):
        self.assert_invalid_birth_date(
            "1980-02-30"
        )

    def test_invalid_calendar_month(self):
        self.assert_invalid_birth_date(
            "1980-13-01"
        )

    def test_arbitrary_text_birth_date(self):
        self.assert_invalid_birth_date(
            "not-a-date"
        )

    def test_numeric_birth_date(self):
        self.assert_invalid_birth_date(
            19800224
        )

    def test_slash_formatted_birth_date(self):
        self.assert_invalid_birth_date(
            "1965/02/24"
        )

    def test_future_birth_date(self):
        self.assert_invalid_birth_date(
            self.future_date()
        )

    def test_empty_birth_date(self):
        self.assert_invalid_birth_date("")

    def test_patch_valid_birth_date(self):
        original = self.manager_snapshot()

        response = self.client.patch(
            self.detail_url,
            {"date_of_birth": "1979-06-15"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.manager.refresh_from_db()

        self.assertEqual(
            str(self.manager.date_of_birth),
            "1979-06-15",
        )

        expected = [
            {
                **item,
                "date_of_birth": self.manager.date_of_birth,
            }
            if item["id"] == self.manager.pk
            else item
            for item in original
        ]

        self.assertEqual(
            self.manager_snapshot(),
            expected,
        )

    def test_patch_invalid_birth_date(self):
        original = self.manager_snapshot()

        response = self.client.patch(
            self.detail_url,
            {
                "date_of_birth": "invalid-date",
                "nationality": "German",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(
            "date_of_birth",
            response.data,
        )

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def test_patch_future_birth_date(self):
        original = self.manager_snapshot()

        response = self.client.patch(
            self.detail_url,
            {"date_of_birth": self.future_date()},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(
            "date_of_birth",
            response.data,
        )

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def test_put_invalid_birth_date(self):
        original = self.manager_snapshot()

        payload = self.payload.copy()
        payload["date_of_birth"] = "1980-02-30"

        response = self.client.put(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(
            "date_of_birth",
            response.data,
        )

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )


from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class ManagerBirthDateMigrationTests(TransactionTestCase):

    migrate_from = [
        ("managers", "0001_initial"),
    ]

    migrate_to = [
        ("managers", "0003_alter_manager_date_of_birth"),
    ]

    def setUp(self):
        super().setUp()

        self.addCleanup(self.restore_latest_schema)

        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_from)

        self.old_apps = executor.loader.project_state(
            self.migrate_from
        ).apps

        self.OldManager = self.old_apps.get_model(
            "managers", "Manager"
        )

        OldLeague = self.old_apps.get_model(
            "leagues", "League"
        )

        OldClub = self.old_apps.get_model(
            "clubs", "Club"
        )

        self.league = OldLeague.objects.create(
            name="Premier League",
            country="England",
            code="EPL",
            founded=1992,
        )

        self.club = OldClub.objects.create(
            name="Liverpool",
            short_name="LIV",
            league=self.league,
            city="Liverpool",
            founded=1892,
            stadium_name="Anfield",
        )

    def restore_latest_schema(self):
        executor = MigrationExecutor(connection)

        # Remove synthetic legacy records before restoring
        # the schema, including intentionally invalid dates.
        applied = executor.loader.applied_migrations

        if ("managers", "0003_alter_manager_date_of_birth") not in applied:
            with connection.cursor() as cursor:
                cursor.execute(
                    'DELETE FROM "managers_manager"'
                )

        executor = MigrationExecutor(connection)
        executor.migrate(
            executor.loader.graph.leaf_nodes()
        )

    def create_legacy_manager(self, birth_date):
        return self.OldManager.objects.create(
            first_name="Test",
            last_name="Manager",
            nationality="German",
            date_of_birth=birth_date,
            appointed_date=date(2024, 5, 29),
            club_id=self.club.pk,
        )

    def migrate_forward(self):
        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_to)

        new_apps = executor.loader.project_state(
            self.migrate_to
        ).apps

        return new_apps.get_model(
            "managers", "Manager"
        )

    def assert_successful_migration(
        self, legacy_value, expected_value
    ):
        manager = self.create_legacy_manager(
            legacy_value
        )

        original = self.OldManager.objects.values().get(
            pk=manager.pk
        )

        NewManager = self.migrate_forward()

        expected = {
            **original,
            "date_of_birth": expected_value,
        }

        migrated = NewManager.objects.values().get(
            pk=manager.pk
        )

        self.assertEqual(migrated, expected)
        self.assertEqual(NewManager.objects.count(), 1)

    def test_slash_date_is_normalized(self):
        self.assert_successful_migration(
            "1965/02/24",
            date(1965, 2, 24),
        )

    def test_iso_date_is_preserved(self):
        self.assert_successful_migration(
            "1978-09-17",
            date(1978, 9, 17),
        )

    def test_null_date_is_preserved(self):
        self.assert_successful_migration(
            None,
            None,
        )

    def test_empty_date_becomes_null(self):
        self.assert_successful_migration(
            "",
            None,
        )

    def test_whitespace_date_becomes_null(self):
        self.assert_successful_migration(
            "   ",
            None,
        )

    def test_surrounding_whitespace_is_removed(self):
        self.assert_successful_migration(
            " 1965/02/24 ",
            date(1965, 2, 24),
        )

    def test_valid_leap_year_is_preserved(self):
        self.assert_successful_migration(
            "1980/02/29",
            date(1980, 2, 29),
        )

    def assert_invalid_legacy_date(self, value):
        self.create_legacy_manager(value)

        original = list(
            self.OldManager.objects.order_by("pk").values()
        )

        with self.assertRaisesRegex(
            ValueError,
            "invalid date of birth",
        ):
            self.migrate_forward()

        self.assertEqual(
            list(
                self.OldManager.objects.order_by("pk").values()
            ),
            original,
        )

        executor = MigrationExecutor(connection)

        self.assertNotIn(
            ("managers", "0002_normalize_manager_birth_dates"),
            executor.loader.applied_migrations,
        )

    def test_invalid_calendar_date_stops_migration(self):
        self.assert_invalid_legacy_date(
            "1980-02-30"
        )

    def test_arbitrary_text_stops_migration(self):
        self.assert_invalid_legacy_date(
            "not-a-date"
        )

    def test_unsupported_date_format_stops_migration(self):
        self.assert_invalid_legacy_date(
            "24/02/1965"
        )


class ManagerAppointmentDateTests(TestCase):

    def setUp(self):
        ManagerCRUDTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def assert_valid_appointment_date(self, value):
        original = self.manager_snapshot()

        payload = self.payload.copy()
        payload["appointed_date"] = value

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

        manager = Manager.objects.get(
            pk=response.data["id"]
        )

        self.assertEqual(
            manager.appointed_date.isoformat(),
            value,
        )

        self.assertEqual(
            response.data["appointed_date"],
            value,
        )

        self.assertEqual(
            Manager.objects.count(),
            len(original) + 1,
        )

        self.assertEqual(
            list(
                Manager.objects.exclude(pk=manager.pk)
                .order_by("pk")
                .values()
            ),
            original,
        )

    def assert_invalid_appointment_date(self, value):
        original = self.manager_snapshot()

        payload = self.payload.copy()
        payload["appointed_date"] = value

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(
            "appointed_date",
            response.data,
        )

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def test_valid_historical_appointment_date(self):
        self.assert_valid_appointment_date(
            "2024-05-29"
        )

    def test_appointment_date_today(self):
        from django.utils import timezone

        self.assert_valid_appointment_date(
            timezone.localdate().isoformat()
        )

    def test_future_appointment_date(self):
        from datetime import timedelta
        from django.utils import timezone

        future = (
            timezone.localdate() + timedelta(days=30)
        )

        self.assert_valid_appointment_date(
            future.isoformat()
        )

    def test_valid_leap_year_appointment_date(self):
        self.assert_valid_appointment_date(
            "2024-02-29"
        )

    def test_invalid_leap_year_appointment_date(self):
        self.assert_invalid_appointment_date(
            "2023-02-29"
        )

    def test_invalid_calendar_day(self):
        self.assert_invalid_appointment_date(
            "2024-02-30"
        )

    def test_invalid_calendar_month(self):
        self.assert_invalid_appointment_date(
            "2024-13-01"
        )

    def test_arbitrary_text_appointment_date(self):
        self.assert_invalid_appointment_date(
            "not-a-date"
        )

    def test_numeric_appointment_date(self):
        self.assert_invalid_appointment_date(
            20240529
        )

    def test_slash_formatted_appointment_date(self):
        self.assert_invalid_appointment_date(
            "2024/05/29"
        )

    def test_empty_appointment_date(self):
        self.assert_invalid_appointment_date("")

    def test_patch_valid_appointment_date(self):
        original = self.manager_snapshot()

        response = self.client.patch(
            self.detail_url,
            {"appointed_date": "2025-01-15"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.manager.refresh_from_db()

        self.assertEqual(
            self.manager.appointed_date,
            date(2025, 1, 15),
        )

        expected = [
            {
                **item,
                "appointed_date": date(2025, 1, 15),
            }
            if item["id"] == self.manager.pk
            else item
            for item in original
        ]

        self.assertEqual(
            self.manager_snapshot(),
            expected,
        )

    def test_patch_invalid_appointment_date(self):
        original = self.manager_snapshot()

        response = self.client.patch(
            self.detail_url,
            {
                "appointed_date": "invalid-date",
                "nationality": "German",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(
            "appointed_date",
            response.data,
        )

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def test_put_invalid_appointment_date(self):
        original = self.manager_snapshot()

        payload = self.payload.copy()
        payload["appointed_date"] = "2024-02-30"

        response = self.client.put(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(
            "appointed_date",
            response.data,
        )

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )


class ManagerDateRelationshipTests(TestCase):

    def setUp(self):
        ManagerCRUDTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def assert_valid_creation(self, birth_date, appointed_date):
        original = self.manager_snapshot()

        payload = self.payload.copy()
        payload["date_of_birth"] = birth_date
        payload["appointed_date"] = appointed_date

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

        manager = Manager.objects.get(
            pk=response.data["id"]
        )

        self.assertEqual(
            manager.date_of_birth,
            date.fromisoformat(birth_date)
            if birth_date is not None else None,
        )

        self.assertEqual(
            manager.appointed_date,
            date.fromisoformat(appointed_date)
            if appointed_date is not None else None,
        )

        self.assertEqual(
            Manager.objects.count(),
            len(original) + 1,
        )

        self.assertEqual(
            list(
                Manager.objects.exclude(pk=manager.pk)
                .order_by("pk")
                .values()
            ),
            original,
        )

    def assert_invalid_request(self, method, url, payload):
        original = self.manager_snapshot()

        response = getattr(self.client, method)(
            url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(
            "appointed_date",
            response.data,
        )

        self.assertEqual(
            self.manager_snapshot(),
            original,
        )

    def assert_valid_patch(self, payload, expected_changes):
        original = self.manager_snapshot()

        response = self.client.patch(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        expected = [
            {**item, **expected_changes}
            if item["id"] == self.manager.pk
            else item
            for item in original
        ]

        self.assertEqual(
            self.manager_snapshot(),
            expected,
        )

    def test_appointment_after_birth(self):
        self.assert_valid_creation(
            "1980-02-24",
            "2024-05-29",
        )

    def test_appointment_on_birth_date(self):
        self.assert_valid_creation(
            "1980-02-24",
            "1980-02-24",
        )

    def test_appointment_before_birth(self):
        payload = self.payload.copy()
        payload["date_of_birth"] = "1980-02-24"
        payload["appointed_date"] = "1975-05-29"

        self.assert_invalid_request(
            "post",
            self.list_url,
            payload,
        )

    def test_null_birth_date(self):
        self.assert_valid_creation(
            None,
            "2024-05-29",
        )

    def test_null_appointment_date(self):
        self.assert_valid_creation(
            "1980-02-24",
            None,
        )

    def test_both_dates_null(self):
        self.assert_valid_creation(None, None)

    def test_future_appointment_after_birth(self):
        from datetime import timedelta
        from django.utils import timezone

        future = (
            timezone.localdate() + timedelta(days=30)
        )

        self.assert_valid_creation(
            "1980-02-24",
            future.isoformat(),
        )

    def test_patch_appointment_before_existing_birth(self):
        self.assert_invalid_request(
            "patch",
            self.detail_url,
            {
                "appointed_date": "1970-01-01",
                "nationality": "German",
            },
        )

    def test_patch_birth_after_existing_appointment(self):
        self.assert_invalid_request(
            "patch",
            self.detail_url,
            {"date_of_birth": "2025-01-01"},
        )

    def test_patch_both_dates_invalid_relationship(self):
        self.assert_invalid_request(
            "patch",
            self.detail_url,
            {
                "date_of_birth": "1985-01-01",
                "appointed_date": "1980-01-01",
            },
        )

    def test_patch_both_dates_valid_relationship(self):
        self.assert_valid_patch(
            {
                "date_of_birth": "1985-01-01",
                "appointed_date": "2025-01-01",
            },
            {
                "date_of_birth": date(1985, 1, 1),
                "appointed_date": date(2025, 1, 1),
            },
        )

    def test_patch_clear_birth_date(self):
        self.assert_valid_patch(
            {
                "date_of_birth": None,
                "appointed_date": "1970-01-01",
            },
            {
                "date_of_birth": None,
                "appointed_date": date(1970, 1, 1),
            },
        )

    def test_patch_clear_appointment_date(self):
        self.assert_valid_patch(
            {
                "date_of_birth": "2025-01-01",
                "appointed_date": None,
            },
            {
                "date_of_birth": date(2025, 1, 1),
                "appointed_date": None,
            },
        )

    def test_put_invalid_date_relationship(self):
        payload = self.payload.copy()
        payload["date_of_birth"] = "1985-01-01"
        payload["appointed_date"] = "1980-01-01"

        self.assert_invalid_request(
            "put",
            self.detail_url,
            payload,
        )

    def test_put_omitted_birth_uses_existing_value(self):
        payload = self.payload.copy()
        payload.pop("date_of_birth")
        payload["appointed_date"] = "1970-01-01"

        self.assert_invalid_request(
            "put",
            self.detail_url,
            payload,
        )

    def test_put_omitted_appointment_uses_existing_value(self):
        payload = self.payload.copy()
        payload.pop("appointed_date")
        payload["date_of_birth"] = "2025-01-01"

        self.assert_invalid_request(
            "put",
            self.detail_url,
            payload,
        )


class ManagerClubValidationTests(TestCase):

    def setUp(self):
        ManagerCRUDTests.setUp(self)

        self.occupied_club = Club.objects.create(
            name="Chelsea",
            short_name="CHE",
            league=self.club.league,
            city="London",
            founded=1905,
            stadium_name="Stamford Bridge",
        )

        self.other_manager = Manager.objects.create(
            first_name="Other",
            last_name="Manager",
            nationality="Italian",
            date_of_birth=date(1980, 1, 1),
            appointed_date=date(2024, 7, 1),
            club=self.occupied_club,
        )

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return {
            "managers": self.manager_snapshot(),
            "clubs": list(
                Club.objects.order_by("pk").values()
            ),
            "leagues": list(
                League.objects.order_by("pk").values()
            ),
        }

    def assert_invalid_request(self, method, url, payload):
        original = self.database_snapshot()

        response = getattr(self.client, method)(
            url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn("club", response.data)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_invalid_creation(self, club_id):
        payload = self.payload.copy()
        payload["club"] = club_id

        self.assert_invalid_request(
            "post",
            self.list_url,
            payload,
        )

    def assert_valid_creation(self, club):
        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["club"] = club.pk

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

        manager = Manager.objects.get(
            pk=response.data["id"]
        )

        self.assertEqual(manager.club_id, club.pk)

        ManagerCRUDTests.assert_manager_fields(
            self,
            manager,
            payload,
        )

        self.assertEqual(
            Manager.objects.count(),
            len(original["managers"]) + 1,
        )

        self.assertEqual(
            list(
                Manager.objects.exclude(pk=manager.pk)
                .order_by("pk")
                .values()
            ),
            original["managers"],
        )

        club.refresh_from_db()

        self.assertEqual(club.manager.pk, manager.pk)

        current = self.database_snapshot()

        self.assertEqual(
            current["clubs"],
            original["clubs"],
        )

        self.assertEqual(
            current["leagues"],
            original["leagues"],
        )

    def assert_valid_update(self, method, club):
        original = self.database_snapshot()

        if method == "put":
            payload = self.payload.copy()
            payload["club"] = club.pk
        else:
            payload = {"club": club.pk}

        response = getattr(self.client, method)(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.manager.refresh_from_db()

        self.assertEqual(
            self.manager.club_id,
            club.pk,
        )

        changes = {"club_id": club.pk}

        if method == "put":
            changes.update({
                "first_name": payload["first_name"],
                "last_name": payload["last_name"],
                "nationality": payload["nationality"],
                "date_of_birth": date.fromisoformat(
                    payload["date_of_birth"]
                ),
                "appointed_date": date.fromisoformat(
                    payload["appointed_date"]
                ),
            })

        expected = [
            {**item, **changes}
            if item["id"] == self.manager.pk
            else item
            for item in original["managers"]
        ]

        current = self.database_snapshot()

        self.assertEqual(
            current["managers"],
            expected,
        )

        self.assertEqual(
            current["clubs"],
            original["clubs"],
        )

        self.assertEqual(
            current["leagues"],
            original["leagues"],
        )

        club.refresh_from_db()

        self.assertEqual(
            club.manager.pk,
            self.manager.pk,
        )

    def test_create_manager_for_available_club(self):
        self.assert_valid_creation(self.other_club)

    def test_create_manager_for_occupied_club(self):
        self.assert_invalid_creation(
            self.occupied_club.pk
        )

    def test_create_manager_for_nonexistent_club(self):
        self.assert_invalid_creation(999999)

    def test_create_manager_with_null_club(self):
        self.assert_invalid_creation(None)

    def test_create_manager_with_negative_club_id(self):
        self.assert_invalid_creation(-1)

    def test_create_manager_with_zero_club_id(self):
        self.assert_invalid_creation(0)

    def test_create_manager_with_invalid_club_id(self):
        self.assert_invalid_creation("invalid-club")

    def test_patch_manager_to_available_club(self):
        self.assert_valid_update(
            "patch",
            self.other_club,
        )

    def test_patch_manager_to_occupied_club(self):
        self.assert_invalid_request(
            "patch",
            self.detail_url,
            {
                "club": self.occupied_club.pk,
                "nationality": "German",
            },
        )

    def test_patch_manager_to_nonexistent_club(self):
        self.assert_invalid_request(
            "patch",
            self.detail_url,
            {"club": 999999},
        )

    def test_patch_manager_to_null_club(self):
        self.assert_invalid_request(
            "patch",
            self.detail_url,
            {"club": None},
        )

    def test_patch_manager_with_same_club(self):
        self.assert_valid_update(
            "patch",
            self.club,
        )

    def test_put_manager_to_available_club(self):
        self.assert_valid_update(
            "put",
            self.other_club,
        )

    def test_put_manager_to_occupied_club(self):
        payload = self.payload.copy()
        payload["club"] = self.occupied_club.pk

        self.assert_invalid_request(
            "put",
            self.detail_url,
            payload,
        )

    def test_put_manager_with_same_club(self):
        self.assert_valid_update(
            "put",
            self.club,
        )

    def test_assign_replacement_after_manager_deletion(self):
        original = self.database_snapshot()

        response = self.client.delete(
            self.detail_url
        )

        self.assertEqual(response.status_code, 204)

        expected = [
            item
            for item in original["managers"]
            if item["id"] != self.manager.pk
        ]

        self.assertEqual(
            self.manager_snapshot(),
            expected,
        )

        current = self.database_snapshot()

        self.assertEqual(
            current["clubs"],
            original["clubs"],
        )

        self.assertEqual(
            current["leagues"],
            original["leagues"],
        )

        self.assert_valid_creation(self.club)


class ManagerClubFilteringTests(TestCase):

    def setUp(self):
        ManagerClubValidationTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def assert_filter_results(self, params, expected_ids):
        original = self.database_snapshot()

        response = self.client.get(
            self.list_url,
            params,
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        actual_ids = [
            item["id"]
            for item in response.data
        ]

        self.assertCountEqual(
            actual_ids,
            expected_ids,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_invalid_filter(self, value):
        original = self.database_snapshot()

        response = self.client.get(
            self.list_url,
            {"club": value},
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(
            "club",
            response.data,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_no_club_filter_returns_all_managers(self):
        self.assert_filter_results(
            {},
            [
                self.manager.pk,
                self.other_manager.pk,
            ],
        )

    def test_filter_by_first_occupied_club(self):
        self.assert_filter_results(
            {"club": self.club.pk},
            [self.manager.pk],
        )

    def test_filter_by_second_occupied_club(self):
        self.assert_filter_results(
            {"club": self.occupied_club.pk},
            [self.other_manager.pk],
        )

    def test_filter_by_unoccupied_club(self):
        self.assert_filter_results(
            {"club": self.other_club.pk},
            [],
        )

    def test_filter_by_nonexistent_club(self):
        self.assert_filter_results(
            {"club": 999999},
            [],
        )

    def test_empty_club_filter_returns_all_managers(self):
        self.assert_filter_results(
            {"club": ""},
            [
                self.manager.pk,
                self.other_manager.pk,
            ],
        )

    def test_zero_club_filter(self):
        self.assert_invalid_filter("0")

    def test_negative_club_filter(self):
        self.assert_invalid_filter("-1")

    def test_alphabetic_club_filter(self):
        self.assert_invalid_filter("invalid-club")

    def test_decimal_club_filter(self):
        self.assert_invalid_filter("1.5")

    def test_whitespace_only_club_filter(self):
        self.assert_invalid_filter("   ")

    def test_maximum_supported_club_id(self):
        from django.db import connection

        _, maximum = connection.ops.integer_field_range(
            Club._meta.pk.get_internal_type()
        )

        self.assertIsNotNone(maximum)

        self.assert_filter_results(
            {"club": maximum},
            [],
        )

    def test_club_id_exceeds_supported_range(self):
        from django.db import connection

        _, maximum = connection.ops.integer_field_range(
            Club._meta.pk.get_internal_type()
        )

        self.assertIsNotNone(maximum)

        self.assert_invalid_filter(
            str(maximum + 1)
        )


class ManagerNationalityFilteringTests(TestCase):

    def setUp(self):
        ManagerClubFilteringTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def assert_filter_results(self, params, expected_ids):
        ManagerClubFilteringTests.assert_filter_results(
            self,
            params,
            expected_ids,
        )

    def assert_invalid_nationality_filter(self, value):
        original = self.database_snapshot()

        response = self.client.get(
            self.list_url,
            {"nationality": value},
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(
            "nationality",
            response.data,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_no_nationality_filter(self):
        self.assert_filter_results(
            {},
            [
                self.manager.pk,
                self.other_manager.pk,
            ],
        )

    def test_filter_by_dutch_nationality(self):
        self.assert_filter_results(
            {"nationality": "Dutch"},
            [self.manager.pk],
        )

    def test_filter_by_italian_nationality(self):
        self.assert_filter_results(
            {"nationality": "Italian"},
            [self.other_manager.pk],
        )

    def test_lowercase_nationality_filter(self):
        self.assert_filter_results(
            {"nationality": "dutch"},
            [self.manager.pk],
        )

    def test_uppercase_nationality_filter(self):
        self.assert_filter_results(
            {"nationality": "DUTCH"},
            [self.manager.pk],
        )

    def test_mixed_case_nationality_filter(self):
        self.assert_filter_results(
            {"nationality": "DuTcH"},
            [self.manager.pk],
        )

    def test_unmatched_nationality_filter(self):
        self.assert_filter_results(
            {"nationality": "German"},
            [],
        )

    def test_partial_nationality_does_not_match(self):
        self.assert_filter_results(
            {"nationality": "Dut"},
            [],
        )

    def test_empty_nationality_filter(self):
        self.assert_filter_results(
            {"nationality": ""},
            [
                self.manager.pk,
                self.other_manager.pk,
            ],
        )

    def test_nationality_with_surrounding_whitespace(self):
        self.assert_filter_results(
            {"nationality": "  Dutch  "},
            [self.manager.pk],
        )

    def test_whitespace_only_nationality_filter(self):
        self.assert_invalid_nationality_filter("   ")

    def test_nationality_exceeds_maximum_length(self):
        maximum = Manager._meta.get_field(
            "nationality"
        ).max_length

        self.assert_invalid_nationality_filter(
            "A" * (maximum + 1)
        )

    def test_nationality_at_maximum_length(self):
        maximum = Manager._meta.get_field(
            "nationality"
        ).max_length

        self.assert_filter_results(
            {"nationality": "A" * maximum},
            [],
        )

    def test_multiple_managers_with_same_nationality(self):
        additional_manager = Manager.objects.create(
            first_name="Additional",
            last_name="Manager",
            nationality="Dutch",
            date_of_birth=date(1982, 1, 1),
            appointed_date=date(2025, 1, 1),
            club=self.other_club,
        )

        self.assert_filter_results(
            {"nationality": "Dutch"},
            [
                self.manager.pk,
                additional_manager.pk,
            ],
        )

    def test_nationality_containing_spaces(self):
        additional_manager = Manager.objects.create(
            first_name="Additional",
            last_name="Manager",
            nationality="South African",
            date_of_birth=date(1982, 1, 1),
            appointed_date=date(2025, 1, 1),
            club=self.other_club,
        )

        self.assert_filter_results(
            {"nationality": "South African"},
            [additional_manager.pk],
        )


class ManagerLeagueFilteringTests(TestCase):

    def setUp(self):
        ManagerClubFilteringTests.setUp(self)

        self.spanish_league = League.objects.create(
            name="La Liga",
            country="Spain",
            code="LL",
            founded=1929,
        )

        self.empty_league = League.objects.create(
            name="Bundesliga",
            country="Germany",
            code="BL",
            founded=1963,
        )

        self.unmanaged_league = League.objects.create(
            name="Serie A",
            country="Italy",
            code="SA",
            founded=1929,
        )

        self.spanish_club = Club.objects.create(
            name="Barcelona",
            short_name="BAR",
            city="Barcelona",
            founded=1899,
            stadium_name="Camp Nou",
            league=self.spanish_league,
        )

        self.unmanaged_club = Club.objects.create(
            name="AC Milan",
            short_name="MIL",
            city="Milan",
            founded=1899,
            stadium_name="San Siro",
            league=self.unmanaged_league,
        )

        self.spanish_manager = Manager.objects.create(
            first_name="Spanish",
            last_name="Manager",
            nationality="Spanish",
            date_of_birth=date(1980, 1, 1),
            appointed_date=date(2025, 1, 1),
            club=self.spanish_club,
        )

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def assert_filter_results(self, params, expected_ids):
        ManagerClubFilteringTests.assert_filter_results(
            self,
            params,
            expected_ids,
        )

    def assert_invalid_league_filter(self, value):
        original = self.database_snapshot()

        response = self.client.get(
            self.list_url,
            {"league": value},
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(
            "league",
            response.data,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_no_league_filter_returns_all_managers(self):
        self.assert_filter_results(
            {},
            [
                self.manager.pk,
                self.other_manager.pk,
                self.spanish_manager.pk,
            ],
        )

    def test_filter_by_premier_league(self):
        self.assert_filter_results(
            {"league": self.league.pk},
            [
                self.manager.pk,
                self.other_manager.pk,
            ],
        )

    def test_filter_by_la_liga(self):
        self.assert_filter_results(
            {"league": self.spanish_league.pk},
            [self.spanish_manager.pk],
        )

    def test_filter_by_league_without_clubs(self):
        self.assert_filter_results(
            {"league": self.empty_league.pk},
            [],
        )

    def test_filter_by_league_without_managers(self):
        self.assert_filter_results(
            {"league": self.unmanaged_league.pk},
            [],
        )

    def test_filter_by_nonexistent_league(self):
        self.assert_filter_results(
            {"league": 999999},
            [],
        )

    def test_empty_league_filter(self):
        self.assert_filter_results(
            {"league": ""},
            [
                self.manager.pk,
                self.other_manager.pk,
                self.spanish_manager.pk,
            ],
        )

    def test_zero_league_filter(self):
        self.assert_invalid_league_filter("0")

    def test_negative_league_filter(self):
        self.assert_invalid_league_filter("-1")

    def test_alphabetic_league_filter(self):
        self.assert_invalid_league_filter("invalid-league")

    def test_decimal_league_filter(self):
        self.assert_invalid_league_filter("1.5")

    def test_whitespace_only_league_filter(self):
        self.assert_invalid_league_filter("   ")

    def test_maximum_supported_league_id(self):
        from django.db import connection

        _, maximum = connection.ops.integer_field_range(
            League._meta.pk.get_internal_type()
        )

        self.assertIsNotNone(maximum)

        self.assert_filter_results(
            {"league": maximum},
            [],
        )

    def test_league_id_exceeds_supported_range(self):
        from django.db import connection

        _, maximum = connection.ops.integer_field_range(
            League._meta.pk.get_internal_type()
        )

        self.assertIsNotNone(maximum)

        self.assert_invalid_league_filter(
            str(maximum + 1)
        )


class ManagerCombinedFilteringTests(TestCase):

    def setUp(self):
        ManagerLeagueFilteringTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def assert_filter_results(self, params, expected_ids):
        ManagerClubFilteringTests.assert_filter_results(
            self,
            params,
            expected_ids,
        )

    def assert_invalid_combination(self, params, field):
        original = self.database_snapshot()

        response = self.client.get(
            self.list_url,
            params,
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(field, response.data)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_matching_club_and_nationality(self):
        self.assert_filter_results(
            {
                "club": self.club.pk,
                "nationality": "Dutch",
            },
            [self.manager.pk],
        )

    def test_conflicting_club_and_nationality(self):
        self.assert_filter_results(
            {
                "club": self.club.pk,
                "nationality": "Italian",
            },
            [],
        )

    def test_matching_club_and_league(self):
        self.assert_filter_results(
            {
                "club": self.club.pk,
                "league": self.league.pk,
            },
            [self.manager.pk],
        )

    def test_conflicting_club_and_league(self):
        self.assert_filter_results(
            {
                "club": self.club.pk,
                "league": self.spanish_league.pk,
            },
            [],
        )

    def test_matching_nationality_and_league(self):
        self.assert_filter_results(
            {
                "nationality": "Italian",
                "league": self.league.pk,
            },
            [self.other_manager.pk],
        )

    def test_conflicting_nationality_and_league(self):
        self.assert_filter_results(
            {
                "nationality": "Spanish",
                "league": self.league.pk,
            },
            [],
        )

    def test_all_three_filters_match(self):
        self.assert_filter_results(
            {
                "club": self.spanish_club.pk,
                "nationality": "Spanish",
                "league": self.spanish_league.pk,
            },
            [self.spanish_manager.pk],
        )

    def test_all_three_with_conflicting_nationality(self):
        self.assert_filter_results(
            {
                "club": self.club.pk,
                "nationality": "Italian",
                "league": self.league.pk,
            },
            [],
        )

    def test_all_three_with_conflicting_league(self):
        self.assert_filter_results(
            {
                "club": self.club.pk,
                "nationality": "Dutch",
                "league": self.spanish_league.pk,
            },
            [],
        )

    def test_case_insensitive_combined_filtering(self):
        self.assert_filter_results(
            {
                "club": self.club.pk,
                "nationality": "  dUtCh  ",
                "league": self.league.pk,
            },
            [self.manager.pk],
        )

    def test_empty_club_with_valid_filters(self):
        self.assert_filter_results(
            {
                "club": "",
                "nationality": "Dutch",
                "league": self.league.pk,
            },
            [self.manager.pk],
        )

    def test_empty_nationality_with_valid_filters(self):
        self.assert_filter_results(
            {
                "club": self.club.pk,
                "nationality": "",
                "league": self.league.pk,
            },
            [self.manager.pk],
        )

    def test_empty_league_with_valid_filters(self):
        self.assert_filter_results(
            {
                "club": self.club.pk,
                "nationality": "Dutch",
                "league": "",
            },
            [self.manager.pk],
        )

    def test_all_filters_empty(self):
        self.assert_filter_results(
            {
                "club": "",
                "nationality": "",
                "league": "",
            },
            [
                self.manager.pk,
                self.other_manager.pk,
                self.spanish_manager.pk,
            ],
        )

    def test_invalid_club_with_valid_filters(self):
        self.assert_invalid_combination(
            {
                "club": "invalid-club",
                "nationality": "Dutch",
                "league": self.league.pk,
            },
            "club",
        )

    def test_invalid_nationality_with_valid_filters(self):
        self.assert_invalid_combination(
            {
                "club": self.club.pk,
                "nationality": "   ",
                "league": self.league.pk,
            },
            "nationality",
        )

    def test_invalid_league_with_valid_filters(self):
        self.assert_invalid_combination(
            {
                "club": self.club.pk,
                "nationality": "Dutch",
                "league": "invalid-league",
            },
            "league",
        )

    def test_nonexistent_club_with_valid_filters(self):
        self.assert_filter_results(
            {
                "club": 999999,
                "nationality": "Dutch",
                "league": self.league.pk,
            },
            [],
        )


class ManagerDetailMutationFilteringTests(TestCase):

    def setUp(self):
        ManagerLeagueFilteringTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def filtered_url(self, params):
        from urllib.parse import urlencode

        return (
            f"{self.detail_url}?"
            f"{urlencode(params)}"
        )

    def matching_filters(self):
        return {
            "club": self.club.pk,
            "nationality": "Dutch",
            "league": self.league.pk,
        }

    def assert_rejected_request(
        self,
        method,
        params,
        expected_status,
        payload=None,
        field=None,
    ):
        original = self.database_snapshot()
        url = self.filtered_url(params)

        request_method = getattr(self.client, method)

        if payload is None:
            response = request_method(url)
        else:
            response = request_method(
                url,
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            expected_status,
            response.data,
        )

        if field is not None:
            self.assertIn(field, response.data)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_successful_detail(self, params):
        original = self.database_snapshot()

        response = self.client.get(
            self.filtered_url(params)
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.assertEqual(
            response.data["id"],
            self.manager.pk,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    # Detail retrieval

    def test_detail_with_matching_club(self):
        self.assert_successful_detail({
            "club": self.club.pk,
        })

    def test_detail_with_nonmatching_club(self):
        self.assert_rejected_request(
            "get",
            {"club": self.occupied_club.pk},
            404,
        )

    def test_detail_with_matching_nationality(self):
        self.assert_successful_detail({
            "nationality": "dUtCh",
        })

    def test_detail_with_nonmatching_nationality(self):
        self.assert_rejected_request(
            "get",
            {"nationality": "Italian"},
            404,
        )

    def test_detail_with_matching_league(self):
        self.assert_successful_detail({
            "league": self.league.pk,
        })

    def test_detail_with_nonmatching_league(self):
        self.assert_rejected_request(
            "get",
            {"league": self.spanish_league.pk},
            404,
        )

    def test_detail_with_all_matching_filters(self):
        self.assert_successful_detail(
            self.matching_filters()
        )

    def test_detail_with_conflicting_combined_filters(self):
        params = self.matching_filters()
        params["nationality"] = "Spanish"

        self.assert_rejected_request(
            "get",
            params,
            404,
        )

    def test_detail_with_invalid_club_filter(self):
        self.assert_rejected_request(
            "get",
            {"club": "invalid"},
            400,
            field="club",
        )

    def test_detail_with_invalid_nationality_filter(self):
        self.assert_rejected_request(
            "get",
            {"nationality": "   "},
            400,
            field="nationality",
        )

    def test_detail_with_invalid_league_filter(self):
        self.assert_rejected_request(
            "get",
            {"league": "-1"},
            400,
            field="league",
        )

    # PATCH requests

    def test_patch_with_matching_filters(self):
        original = self.database_snapshot()

        response = self.client.patch(
            self.filtered_url(
                self.matching_filters()
            ),
            {"first_name": "Updated"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.manager.refresh_from_db()

        self.assertEqual(
            self.manager.first_name,
            "Updated",
        )

        for manager in original["managers"]:
            if manager["id"] == self.manager.pk:
                manager["first_name"] = "Updated"

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_patch_with_nonmatching_filter(self):
        self.assert_rejected_request(
            "patch",
            {"nationality": "Italian"},
            404,
            {"first_name": "Rejected"},
        )

    def test_patch_with_invalid_filter(self):
        self.assert_rejected_request(
            "patch",
            {"club": "invalid"},
            400,
            {"first_name": "Rejected"},
            field="club",
        )

    def test_patch_changes_filtered_nationality(self):
        original = self.database_snapshot()

        response = self.client.patch(
            self.filtered_url({
                "nationality": "Dutch",
            }),
            {"nationality": "German"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.manager.refresh_from_db()

        self.assertEqual(
            self.manager.nationality,
            "German",
        )

        for manager in original["managers"]:
            if manager["id"] == self.manager.pk:
                manager["nationality"] = "German"

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        response = self.client.get(
            self.filtered_url({
                "nationality": "Dutch",
            })
        )

        self.assertEqual(response.status_code, 404)

        self.assert_successful_detail({
            "nationality": "German",
        })

    # PUT requests

    def test_put_with_matching_filters(self):
        from datetime import date

        original = self.database_snapshot()

        response = self.client.put(
            self.filtered_url(
                self.matching_filters()
            ),
            self.payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.manager.refresh_from_db()

        ManagerCRUDTests.assert_manager_fields(
            self,
            self.manager,
            self.payload,
        )

        for manager in original["managers"]:
            if manager["id"] == self.manager.pk:
                manager.update({
                    "first_name": self.payload["first_name"],
                    "last_name": self.payload["last_name"],
                    "nationality": self.payload["nationality"],
                    "date_of_birth": date.fromisoformat(
                        self.payload["date_of_birth"]
                    ),
                    "appointed_date": date.fromisoformat(
                        self.payload["appointed_date"]
                    ),
                    "club_id": self.payload["club"],
                })

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_put_with_nonmatching_filter(self):
        self.assert_rejected_request(
            "put",
            {"league": self.spanish_league.pk},
            404,
            self.payload,
        )

    def test_put_with_invalid_filter(self):
        self.assert_rejected_request(
            "put",
            {"league": "invalid"},
            400,
            self.payload,
            field="league",
        )

    # DELETE requests

    def test_delete_with_matching_filters(self):
        original = self.database_snapshot()

        response = self.client.delete(
            self.filtered_url(
                self.matching_filters()
            )
        )

        self.assertEqual(
            response.status_code,
            204,
        )

        self.assertFalse(
            Manager.objects.filter(
                pk=self.manager.pk
            ).exists()
        )

        original["managers"] = [
            manager
            for manager in original["managers"]
            if manager["id"] != self.manager.pk
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_delete_with_nonmatching_filter(self):
        self.assert_rejected_request(
            "delete",
            {"club": self.occupied_club.pk},
            404,
        )

    def test_delete_with_invalid_filter(self):
        self.assert_rejected_request(
            "delete",
            {"nationality": "   "},
            400,
            field="nationality",
        )

    # POST creation behaviour

    def test_post_with_invalid_query_filters(self):
        original = self.database_snapshot()

        response = self.client.post(
            (
                f"{self.list_url}"
                "?club=invalid"
                "&nationality="
                "&league=-1"
            ),
            self.payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        created_manager = Manager.objects.get(
            pk=response.data["id"]
        )

        ManagerCRUDTests.assert_manager_fields(
            self,
            created_manager,
            self.payload,
        )

        current = self.database_snapshot()

        self.assertEqual(
            len(current["managers"]),
            len(original["managers"]) + 1,
        )

        current["managers"] = [
            manager
            for manager in current["managers"]
            if manager["id"] != created_manager.pk
        ]

        self.assertEqual(current, original)


class ManagerModelRelationshipTests(TestCase):

    def setUp(self):
        ManagerLeagueFilteringTests.setUp(self)

    def test_manager_forward_club_relationship(self):
        self.assertEqual(
            self.manager.club,
            self.club,
        )

        self.assertEqual(
            self.manager.club_id,
            self.club.pk,
        )

    def test_club_reverse_manager_relationship(self):
        club = Club.objects.get(pk=self.club.pk)

        self.assertEqual(
            club.manager,
            self.manager,
        )

    def test_club_without_manager_raises_exception(self):
        club = Club.objects.get(
            pk=self.other_club.pk
        )

        with self.assertRaises(
            Manager.DoesNotExist
        ):
            _ = club.manager

    def test_club_without_manager_attribute_check(self):
        club = Club.objects.get(
            pk=self.other_club.pk
        )

        self.assertFalse(
            hasattr(club, "manager")
        )

        self.assertFalse(
            Manager.objects.filter(
                club=club
            ).exists()
        )

    def test_manager_indirect_league_relationship(self):
        self.assertEqual(
            self.manager.club.league,
            self.league,
        )

        self.assertEqual(
            self.manager.club.league_id,
            self.league.pk,
        )

    def test_multiple_managers_within_one_league(self):
        managers = Manager.objects.filter(
            club__league=self.league
        )

        self.assertCountEqual(
            managers.values_list("pk", flat=True),
            [
                self.manager.pk,
                self.other_manager.pk,
            ],
        )

    def test_managers_across_different_leagues(self):
        english_managers = Manager.objects.filter(
            club__league=self.league
        )

        spanish_managers = Manager.objects.filter(
            club__league=self.spanish_league
        )

        self.assertCountEqual(
            english_managers.values_list(
                "pk",
                flat=True,
            ),
            [
                self.manager.pk,
                self.other_manager.pk,
            ],
        )

        self.assertCountEqual(
            spanish_managers.values_list(
                "pk",
                flat=True,
            ),
            [self.spanish_manager.pk],
        )

    def test_reverse_relationship_after_creation(self):
        club = Club.objects.get(
            pk=self.other_club.pk
        )

        self.assertFalse(
            hasattr(club, "manager")
        )

        manager = Manager.objects.create(
            first_name="New",
            last_name="Manager",
            nationality="English",
            club=club,
        )

        club.refresh_from_db()

        self.assertEqual(
            club.manager,
            manager,
        )

    def test_reverse_relationship_after_deletion(self):
        club = Club.objects.get(pk=self.club.pk)
        manager_id = self.manager.pk

        self.assertEqual(
            club.manager.pk,
            manager_id,
        )

        self.manager.delete()

        club.refresh_from_db()

        self.assertFalse(
            hasattr(club, "manager")
        )

        self.assertFalse(
            Manager.objects.filter(
                pk=manager_id
            ).exists()
        )

        self.assertTrue(
            Club.objects.filter(
                pk=club.pk
            ).exists()
        )

    def test_manager_and_player_coexistence(self):
        from datetime import date
        from players.models import Player

        player = Player.objects.create(
            first_name="Test",
            last_name="Player",
            nationality="English",
            date_of_birth=date(2000, 1, 1),
            club=self.club,
            position=Player.Position.MIDFIELDER,
            shirt_number=8,
        )

        club = Club.objects.get(pk=self.club.pk)

        self.assertEqual(
            club.manager,
            self.manager,
        )

        self.assertCountEqual(
            club.players.values_list(
                "pk",
                flat=True,
            ),
            [player.pk],
        )

        self.assertEqual(
            player.club,
            self.manager.club,
        )

    def test_manager_and_stadium_coexistence(self):
        from stadiums.models import Stadium

        stadium = Stadium.objects.create(
            name="Anfield",
            city="Liverpool",
            capacity=61276,
            opened=1884,
            club=self.club,
        )

        club = Club.objects.get(pk=self.club.pk)

        self.assertEqual(
            club.manager,
            self.manager,
        )

        self.assertEqual(
            club.stadium,
            stadium,
        )

        self.assertEqual(
            stadium.club,
            self.manager.club,
        )

    def test_manager_string_representation(self):
        expected = (
            f"{self.manager.first_name} "
            f"{self.manager.last_name}"
        )

        self.assertEqual(
            str(self.manager),
            expected,
        )


class ManagerReassignmentTests(TestCase):

    def setUp(self):
        ManagerLeagueFilteringTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def assert_reassignment(
        self,
        previous_club,
        destination_club,
    ):
        self.manager.refresh_from_db()
        previous_club.refresh_from_db()
        destination_club.refresh_from_db()

        self.assertEqual(
            self.manager.club_id,
            destination_club.pk,
        )

        self.assertEqual(
            destination_club.manager.pk,
            self.manager.pk,
        )

        self.assertFalse(
            hasattr(previous_club, "manager")
        )

    def assert_only_club_changed(
        self,
        original,
        destination_club,
    ):
        for manager in original["managers"]:
            if manager["id"] == self.manager.pk:
                manager["club_id"] = destination_club.pk

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_orm_reassignment_within_same_league(self):
        original = self.database_snapshot()

        self.manager.club = self.other_club
        self.manager.save(update_fields=["club"])

        self.assert_reassignment(
            self.club,
            self.other_club,
        )

        self.assert_only_club_changed(
            original,
            self.other_club,
        )

    def test_orm_reassignment_across_leagues(self):
        original = self.database_snapshot()

        self.manager.club = self.unmanaged_club
        self.manager.save(update_fields=["club"])

        self.assert_reassignment(
            self.club,
            self.unmanaged_club,
        )

        self.assertEqual(
            self.manager.club.league_id,
            self.unmanaged_league.pk,
        )

        self.assert_only_club_changed(
            original,
            self.unmanaged_club,
        )

    def test_api_reassignment_across_leagues(self):
        original = self.database_snapshot()

        response = self.client.patch(
            self.detail_url,
            {"club": self.unmanaged_club.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.assertEqual(
            response.data["id"],
            self.manager.pk,
        )

        self.assert_reassignment(
            self.club,
            self.unmanaged_club,
        )

        self.assert_only_club_changed(
            original,
            self.unmanaged_club,
        )

        response = self.client.get(
            self.list_url,
            {"league": self.league.pk},
        )

        self.assertEqual(response.status_code, 200)

        self.assertCountEqual(
            [item["id"] for item in response.data],
            [self.other_manager.pk],
        )

        response = self.client.get(
            self.list_url,
            {"league": self.unmanaged_league.pk},
        )

        self.assertEqual(response.status_code, 200)

        self.assertCountEqual(
            [item["id"] for item in response.data],
            [self.manager.pk],
        )

    def test_previous_club_reverse_relationship(self):
        previous_club = Club.objects.get(
            pk=self.club.pk
        )

        self.assertEqual(
            previous_club.manager,
            self.manager,
        )

        self.manager.club = self.other_club
        self.manager.save(update_fields=["club"])

        previous_club.refresh_from_db()

        with self.assertRaises(
            Manager.DoesNotExist
        ):
            _ = previous_club.manager

        self.assertFalse(
            Manager.objects.filter(
                club=previous_club
            ).exists()
        )

    def test_replacement_appointment_at_previous_club(self):
        self.manager.club = self.other_club
        self.manager.save(update_fields=["club"])

        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["club"] = self.club.pk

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

        replacement = Manager.objects.get(
            pk=response.data["id"]
        )

        self.assertNotEqual(
            replacement.pk,
            self.manager.pk,
        )

        self.club.refresh_from_db()
        self.other_club.refresh_from_db()

        self.assertEqual(
            self.club.manager,
            replacement,
        )

        self.assertEqual(
            self.other_club.manager,
            self.manager,
        )

        current = self.database_snapshot()

        self.assertEqual(
            len(current["managers"]),
            len(original["managers"]) + 1,
        )

        current["managers"] = [
            manager
            for manager in current["managers"]
            if manager["id"] != replacement.pk
        ]

        self.assertEqual(current, original)

    def test_reassignment_to_occupied_club(self):
        original = self.database_snapshot()

        response = self.client.patch(
            self.detail_url,
            {"club": self.spanish_club.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn("club", response.data)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.club.refresh_from_db()
        self.spanish_club.refresh_from_db()

        self.assertEqual(
            self.club.manager,
            self.manager,
        )

        self.assertEqual(
            self.spanish_club.manager,
            self.spanish_manager,
        )

    def test_reassignment_back_to_original_club(self):
        original = self.database_snapshot()

        self.manager.club = self.other_club
        self.manager.save(update_fields=["club"])

        response = self.client.patch(
            self.detail_url,
            {"club": self.club.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.assert_reassignment(
            self.other_club,
            self.club,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_multiple_consecutive_reassignments(self):
        original = self.database_snapshot()

        previous_club = self.club

        for destination in [
            self.other_club,
            self.unmanaged_club,
            self.club,
        ]:
            with self.subTest(
                destination=destination.pk
            ):
                response = self.client.patch(
                    self.detail_url,
                    {"club": destination.pk},
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    200,
                    response.data,
                )

                self.assert_reassignment(
                    previous_club,
                    destination,
                )

                previous_club = destination

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_club_reassignment_to_another_league(self):
        original = self.database_snapshot()

        self.club.league = self.spanish_league
        self.club.save(update_fields=["league"])

        self.manager.refresh_from_db()
        self.club.refresh_from_db()

        self.assertEqual(
            self.manager.club_id,
            self.club.pk,
        )

        self.assertEqual(
            self.club.manager,
            self.manager,
        )

        self.assertEqual(
            self.manager.club.league_id,
            self.spanish_league.pk,
        )

        for club in original["clubs"]:
            if club["id"] == self.club.pk:
                club["league_id"] = self.spanish_league.pk

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_reassignment_preserves_other_app_records(self):
        from datetime import date
        from players.models import Player
        from stadiums.models import Stadium

        for club in [self.club, self.other_club]:
            Player.objects.create(
                first_name="Test",
                last_name="Player",
                nationality="English",
                date_of_birth=date(2000, 1, 1),
                club=club,
                position=Player.Position.MIDFIELDER,
                shirt_number=8,
            )

            Stadium.objects.create(
                name=club.stadium_name,
                city=club.city,
                capacity=50000,
                club=club,
            )

        original = self.database_snapshot()

        players_before = list(
            Player.objects.order_by("pk").values()
        )

        stadiums_before = list(
            Stadium.objects.order_by("pk").values()
        )

        response = self.client.patch(
            self.detail_url,
            {"club": self.other_club.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.assert_reassignment(
            self.club,
            self.other_club,
        )

        self.assert_only_club_changed(
            original,
            self.other_club,
        )

        self.assertEqual(
            list(
                Player.objects.order_by("pk").values()
            ),
            players_before,
        )

        self.assertEqual(
            list(
                Stadium.objects.order_by("pk").values()
            ),
            stadiums_before,
        )


class ManagerDeletionBehaviourTests(TestCase):

    def setUp(self):
        ManagerLeagueFilteringTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def assert_deleted_managers(
        self,
        original,
        deleted_ids,
    ):
        original["managers"] = [
            manager
            for manager in original["managers"]
            if manager["id"] not in deleted_ids
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.assertFalse(
            Manager.objects.filter(
                pk__in=deleted_ids
            ).exists()
        )

    def delete_manager_via_api(self):
        response = self.client.delete(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            204,
        )

    def test_orm_manager_deletion(self):
        original = self.database_snapshot()
        manager_id = self.manager.pk

        self.manager.delete()

        self.assert_deleted_managers(
            original,
            [manager_id],
        )

    def test_api_manager_deletion(self):
        original = self.database_snapshot()
        manager_id = self.manager.pk

        self.delete_manager_via_api()

        self.assert_deleted_managers(
            original,
            [manager_id],
        )

    def test_manager_deletion_preserves_club(self):
        original = self.database_snapshot()

        self.delete_manager_via_api()

        club = Club.objects.get(
            pk=self.club.pk
        )

        self.assertFalse(
            hasattr(club, "manager")
        )

        self.assert_deleted_managers(
            original,
            [self.manager.pk],
        )

    def test_manager_deletion_preserves_league(self):
        original = self.database_snapshot()

        self.delete_manager_via_api()

        league = League.objects.get(
            pk=self.league.pk
        )

        self.assertTrue(
            league.clubs.filter(
                pk=self.club.pk
            ).exists()
        )

        self.assert_deleted_managers(
            original,
            [self.manager.pk],
        )

    def test_manager_deletion_preserves_other_managers(self):
        original = self.database_snapshot()

        self.delete_manager_via_api()

        self.assertCountEqual(
            Manager.objects.values_list(
                "pk",
                flat=True,
            ),
            [
                self.other_manager.pk,
                self.spanish_manager.pk,
            ],
        )

        self.assert_deleted_managers(
            original,
            [self.manager.pk],
        )

    def test_manager_deletion_preserves_players(self):
        from datetime import date
        from players.models import Player

        for club in [self.club, self.occupied_club]:
            Player.objects.create(
                first_name="Test",
                last_name="Player",
                nationality="English",
                date_of_birth=date(2000, 1, 1),
                club=club,
                position=Player.Position.MIDFIELDER,
                shirt_number=8,
            )

        original = self.database_snapshot()

        players_before = list(
            Player.objects.order_by("pk").values()
        )

        self.delete_manager_via_api()

        self.assertEqual(
            list(
                Player.objects.order_by("pk").values()
            ),
            players_before,
        )

        self.assert_deleted_managers(
            original,
            [self.manager.pk],
        )

    def test_manager_deletion_preserves_stadiums(self):
        from stadiums.models import Stadium

        for club in [self.club, self.occupied_club]:
            Stadium.objects.create(
                name=club.stadium_name,
                city=club.city,
                capacity=50000,
                club=club,
            )

        original = self.database_snapshot()

        stadiums_before = list(
            Stadium.objects.order_by("pk").values()
        )

        self.delete_manager_via_api()

        self.assertEqual(
            list(
                Stadium.objects.order_by("pk").values()
            ),
            stadiums_before,
        )

        self.assert_deleted_managers(
            original,
            [self.manager.pk],
        )

    def test_retrieve_deleted_manager(self):
        self.delete_manager_via_api()

        original = self.database_snapshot()

        response = self.client.get(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            404,
            response.data,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_repeated_manager_deletion(self):
        self.delete_manager_via_api()

        original = self.database_snapshot()

        response = self.client.delete(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            404,
            response.data,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_replacement_after_manager_deletion(self):
        deleted_id = self.manager.pk

        self.delete_manager_via_api()

        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["club"] = self.club.pk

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

        replacement = Manager.objects.get(
            pk=response.data["id"]
        )

        self.assertNotEqual(
            replacement.pk,
            deleted_id,
        )

        ManagerCRUDTests.assert_manager_fields(
            self,
            replacement,
            payload,
        )

        self.club.refresh_from_db()

        self.assertEqual(
            self.club.manager,
            replacement,
        )

        current = self.database_snapshot()

        self.assertEqual(
            len(current["managers"]),
            len(original["managers"]) + 1,
        )

        current["managers"] = [
            manager
            for manager in current["managers"]
            if manager["id"] != replacement.pk
        ]

        self.assertEqual(
            current,
            original,
        )

    def test_bulk_manager_deletion_within_league(self):
        original = self.database_snapshot()

        deleted_ids = [
            self.manager.pk,
            self.other_manager.pk,
        ]

        deleted_count, _ = Manager.objects.filter(
            club__league=self.league
        ).delete()

        self.assertEqual(
            deleted_count,
            2,
        )

        self.assert_deleted_managers(
            original,
            deleted_ids,
        )

        self.assertTrue(
            Manager.objects.filter(
                pk=self.spanish_manager.pk
            ).exists()
        )

    def test_bulk_deletion_of_all_managers(self):
        original = self.database_snapshot()

        deleted_ids = list(
            Manager.objects.values_list(
                "pk",
                flat=True,
            )
        )

        deleted_count, _ = (
            Manager.objects.all().delete()
        )

        self.assertEqual(
            deleted_count,
            len(deleted_ids),
        )

        self.assert_deleted_managers(
            original,
            deleted_ids,
        )

        self.assertEqual(
            Manager.objects.count(),
            0,
        )

        for club in Club.objects.all():
            self.assertFalse(
                hasattr(club, "manager")
            )


class ManagerClubCascadeTests(TestCase):

    def setUp(self):
        ManagerLeagueFilteringTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def club_url(self, club):
        return f"/api/clubs/{club.pk}/"

    def assert_clubs_deleted(
        self,
        original,
        deleted_club_ids,
    ):
        original["clubs"] = [
            club
            for club in original["clubs"]
            if club["id"] not in deleted_club_ids
        ]

        original["managers"] = [
            manager
            for manager in original["managers"]
            if manager["club_id"] not in deleted_club_ids
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.assertFalse(
            Club.objects.filter(
                pk__in=deleted_club_ids
            ).exists()
        )

        self.assertFalse(
            Manager.objects.filter(
                club_id__in=deleted_club_ids
            ).exists()
        )

    def delete_club_via_api(self, club):
        response = self.client.delete(
            self.club_url(club)
        )

        self.assertEqual(
            response.status_code,
            204,
            getattr(response, "data", None),
        )

    def test_orm_club_deletion_cascades_manager(self):
        original = self.database_snapshot()

        club_id = self.club.pk
        manager_id = self.manager.pk

        self.club.delete()

        self.assert_clubs_deleted(
            original,
            [club_id],
        )

        self.assertFalse(
            Manager.objects.filter(
                pk=manager_id
            ).exists()
        )

    def test_api_club_deletion_cascades_manager(self):
        original = self.database_snapshot()

        self.delete_club_via_api(self.club)

        self.assert_clubs_deleted(
            original,
            [self.club.pk],
        )

    def test_delete_club_without_manager(self):
        original = self.database_snapshot()

        self.delete_club_via_api(
            self.other_club
        )

        self.assert_clubs_deleted(
            original,
            [self.other_club.pk],
        )

        self.assertEqual(
            Manager.objects.count(),
            3,
        )

    def test_club_deletion_preserves_league(self):
        original = self.database_snapshot()

        self.delete_club_via_api(self.club)

        self.assertTrue(
            League.objects.filter(
                pk=self.league.pk
            ).exists()
        )

        self.assert_clubs_deleted(
            original,
            [self.club.pk],
        )

    def test_club_deletion_preserves_unrelated_managers(self):
        original = self.database_snapshot()

        self.delete_club_via_api(self.club)

        self.assertCountEqual(
            Manager.objects.values_list(
                "pk",
                flat=True,
            ),
            [
                self.other_manager.pk,
                self.spanish_manager.pk,
            ],
        )

        self.assert_clubs_deleted(
            original,
            [self.club.pk],
        )

    def test_retrieve_manager_after_club_deletion(self):
        self.delete_club_via_api(self.club)

        original = self.database_snapshot()

        response = self.client.get(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            404,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_update_manager_after_club_deletion(self):
        self.delete_club_via_api(self.club)

        original = self.database_snapshot()

        for method, payload in [
            ("patch", {"nationality": "German"}),
            ("put", self.payload.copy()),
        ]:
            with self.subTest(method=method):
                request_method = getattr(
                    self.client,
                    method,
                )

                response = request_method(
                    self.detail_url,
                    payload,
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    404,
                    response.data,
                )

                self.assertEqual(
                    self.database_snapshot(),
                    original,
                )

    def test_delete_manager_after_club_deletion(self):
        self.delete_club_via_api(self.club)

        original = self.database_snapshot()

        response = self.client.delete(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            404,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_bulk_club_deletion_cascades_managers(self):
        original = self.database_snapshot()

        deleted_club_ids = [
            self.club.pk,
            self.occupied_club.pk,
        ]

        Club.objects.filter(
            pk__in=deleted_club_ids
        ).delete()

        self.assert_clubs_deleted(
            original,
            deleted_club_ids,
        )

        self.assertCountEqual(
            Manager.objects.values_list(
                "pk",
                flat=True,
            ),
            [self.spanish_manager.pk],
        )

    def test_delete_previous_club_after_reassignment(self):
        self.manager.club = self.other_club
        self.manager.save(update_fields=["club"])

        original = self.database_snapshot()

        self.delete_club_via_api(self.club)

        self.assert_clubs_deleted(
            original,
            [self.club.pk],
        )

        self.manager.refresh_from_db()

        self.assertEqual(
            self.manager.club_id,
            self.other_club.pk,
        )

        self.other_club.refresh_from_db()

        self.assertEqual(
            self.other_club.manager,
            self.manager,
        )

    def test_delete_destination_club_after_reassignment(self):
        self.manager.club = self.other_club
        self.manager.save(update_fields=["club"])

        original = self.database_snapshot()

        self.delete_club_via_api(
            self.other_club
        )

        self.assert_clubs_deleted(
            original,
            [self.other_club.pk],
        )

        self.assertFalse(
            Manager.objects.filter(
                pk=self.manager.pk
            ).exists()
        )

        self.club.refresh_from_db()

        self.assertFalse(
            hasattr(self.club, "manager")
        )

    def test_club_deletion_with_players_and_stadium(self):
        from datetime import date
        from players.models import Player
        from stadiums.models import Stadium

        for club in [
            self.club,
            self.occupied_club,
        ]:
            Player.objects.create(
                first_name="Test",
                last_name="Player",
                nationality="English",
                date_of_birth=date(2000, 1, 1),
                club=club,
                position=Player.Position.MIDFIELDER,
                shirt_number=8,
            )

            Stadium.objects.create(
                name=club.stadium_name,
                city=club.city,
                capacity=50000,
                club=club,
            )

        original = self.database_snapshot()

        players_before = list(
            Player.objects.order_by("pk").values()
        )

        stadiums_before = list(
            Stadium.objects.order_by("pk").values()
        )

        self.delete_club_via_api(self.club)

        self.assert_clubs_deleted(
            original,
            [self.club.pk],
        )

        self.assertEqual(
            list(
                Player.objects.order_by("pk").values()
            ),
            [
                player
                for player in players_before
                if player["club_id"] != self.club.pk
            ],
        )

        self.assertEqual(
            list(
                Stadium.objects.order_by("pk").values()
            ),
            [
                stadium
                for stadium in stadiums_before
                if stadium["club_id"] != self.club.pk
            ],
        )


class ManagerLeagueCascadeTests(TestCase):

    def setUp(self):
        ManagerLeagueFilteringTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def league_url(self, league):
        return f"/api/leagues/{league.pk}/"

    def assert_leagues_deleted(
        self,
        original,
        deleted_league_ids,
    ):
        deleted_club_ids = [
            club["id"]
            for club in original["clubs"]
            if club["league_id"] in deleted_league_ids
        ]

        original["leagues"] = [
            league
            for league in original["leagues"]
            if league["id"] not in deleted_league_ids
        ]

        original["clubs"] = [
            club
            for club in original["clubs"]
            if club["id"] not in deleted_club_ids
        ]

        original["managers"] = [
            manager
            for manager in original["managers"]
            if manager["club_id"] not in deleted_club_ids
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.assertFalse(
            League.objects.filter(
                pk__in=deleted_league_ids
            ).exists()
        )

        self.assertFalse(
            Club.objects.filter(
                pk__in=deleted_club_ids
            ).exists()
        )

        self.assertFalse(
            Manager.objects.filter(
                club_id__in=deleted_club_ids
            ).exists()
        )

    def delete_league_via_api(self, league):
        response = self.client.delete(
            self.league_url(league)
        )

        self.assertEqual(
            response.status_code,
            204,
            getattr(response, "data", None),
        )

    def test_orm_league_deletion_cascades_managers(self):
        original = self.database_snapshot()
        league_id = self.league.pk

        manager_ids = [
            self.manager.pk,
            self.other_manager.pk,
        ]

        self.league.delete()

        self.assert_leagues_deleted(
            original,
            [league_id],
        )

        self.assertFalse(
            Manager.objects.filter(
                pk__in=manager_ids
            ).exists()
        )

    def test_api_league_deletion_cascades_managers(self):
        original = self.database_snapshot()

        self.delete_league_via_api(
            self.league
        )

        self.assert_leagues_deleted(
            original,
            [self.league.pk],
        )

    def test_delete_league_without_clubs(self):
        original = self.database_snapshot()

        self.delete_league_via_api(
            self.empty_league
        )

        self.assert_leagues_deleted(
            original,
            [self.empty_league.pk],
        )

        self.assertEqual(
            Manager.objects.count(),
            3,
        )

    def test_delete_league_without_managers(self):
        original = self.database_snapshot()

        self.delete_league_via_api(
            self.unmanaged_league
        )

        self.assert_leagues_deleted(
            original,
            [self.unmanaged_league.pk],
        )

        self.assertEqual(
            Manager.objects.count(),
            3,
        )

        self.assertFalse(
            Club.objects.filter(
                pk=self.unmanaged_club.pk
            ).exists()
        )

    def test_league_deletion_preserves_unrelated_leagues(self):
        original = self.database_snapshot()

        self.delete_league_via_api(
            self.league
        )

        self.assert_leagues_deleted(
            original,
            [self.league.pk],
        )

        self.spanish_manager.refresh_from_db()

        self.assertEqual(
            self.spanish_manager.club_id,
            self.spanish_club.pk,
        )

        self.assertEqual(
            self.spanish_manager.club.league_id,
            self.spanish_league.pk,
        )

        self.assertCountEqual(
            Manager.objects.values_list(
                "pk",
                flat=True,
            ),
            [self.spanish_manager.pk],
        )

    def test_retrieve_manager_after_league_deletion(self):
        self.delete_league_via_api(
            self.league
        )

        original = self.database_snapshot()

        response = self.client.get(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            404,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_update_manager_after_league_deletion(self):
        self.delete_league_via_api(
            self.league
        )

        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["club"] = self.unmanaged_club.pk

        for method, data in [
            ("patch", {"nationality": "German"}),
            ("put", payload),
        ]:
            with self.subTest(method=method):
                request_method = getattr(
                    self.client,
                    method,
                )

                response = request_method(
                    self.detail_url,
                    data,
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    404,
                    response.data,
                )

                self.assertEqual(
                    self.database_snapshot(),
                    original,
                )

    def test_delete_manager_after_league_deletion(self):
        self.delete_league_via_api(
            self.league
        )

        original = self.database_snapshot()

        response = self.client.delete(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            404,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_bulk_league_deletion_cascades_managers(self):
        original = self.database_snapshot()

        deleted_league_ids = [
            self.league.pk,
            self.spanish_league.pk,
        ]

        League.objects.filter(
            pk__in=deleted_league_ids
        ).delete()

        self.assert_leagues_deleted(
            original,
            deleted_league_ids,
        )

        self.assertEqual(
            Manager.objects.count(),
            0,
        )

    def test_delete_previous_league_after_manager_transfer(self):
        self.manager.club = self.unmanaged_club
        self.manager.save(update_fields=["club"])

        original = self.database_snapshot()

        self.delete_league_via_api(
            self.league
        )

        self.assert_leagues_deleted(
            original,
            [self.league.pk],
        )

        self.manager.refresh_from_db()

        self.assertEqual(
            self.manager.club_id,
            self.unmanaged_club.pk,
        )

        self.assertEqual(
            self.manager.club.league_id,
            self.unmanaged_league.pk,
        )

        self.unmanaged_club.refresh_from_db()

        self.assertEqual(
            self.unmanaged_club.manager,
            self.manager,
        )

    def test_delete_destination_league_after_manager_transfer(self):
        self.manager.club = self.unmanaged_club
        self.manager.save(update_fields=["club"])

        original = self.database_snapshot()

        self.delete_league_via_api(
            self.unmanaged_league
        )

        self.assert_leagues_deleted(
            original,
            [self.unmanaged_league.pk],
        )

        self.assertFalse(
            Manager.objects.filter(
                pk=self.manager.pk
            ).exists()
        )

        self.club.refresh_from_db()

        self.assertFalse(
            hasattr(self.club, "manager")
        )

    def test_delete_previous_league_after_club_transfer(self):
        self.club.league = self.spanish_league
        self.club.save(update_fields=["league"])

        original = self.database_snapshot()

        self.delete_league_via_api(
            self.league
        )

        self.assert_leagues_deleted(
            original,
            [self.league.pk],
        )

        self.club.refresh_from_db()
        self.manager.refresh_from_db()

        self.assertEqual(
            self.club.league_id,
            self.spanish_league.pk,
        )

        self.assertEqual(
            self.manager.club_id,
            self.club.pk,
        )

        self.assertEqual(
            self.club.manager,
            self.manager,
        )


class ManagerCrossApplicationTests(TestCase):

    def setUp(self):
        from datetime import date
        from django.utils import timezone
        from competitions.models import (
            Competition,
            Season,
            CompetitionEntry,
            KnockoutRound,
            KnockoutTie,
        )
        from fixtures.models import Match
        from players.models import Player
        from stadiums.models import Stadium

        ManagerLeagueFilteringTests.setUp(self)

        self.competition = Competition.objects.create(
            name="Test Domestic Cup",
            country="England",
            competition_type="DOMESTIC_CUP",
        )

        self.season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
            is_current=True,
        )

        for club in [
            self.club,
            self.occupied_club,
            self.other_club,
        ]:
            CompetitionEntry.objects.create(
                season=self.season,
                club=club,
            )

            Player.objects.create(
                first_name="Test",
                last_name="Player",
                nationality="English",
                date_of_birth=date(2000, 1, 1),
                club=club,
                position=Player.Position.MIDFIELDER,
                shirt_number=8,
            )

            Stadium.objects.create(
                name=club.stadium_name,
                city=club.city,
                capacity=50000,
                club=club,
            )

        self.knockout_round = (
            KnockoutRound.objects.create(
                season=self.season,
                name="FINAL",
                order=1,
                tie_format="SINGLE_LEG",
            )
        )

        self.knockout_tie = KnockoutTie.objects.create(
            knockout_round=self.knockout_round,
            home_club=self.club,
            away_club=self.occupied_club,
        )

        self.match = Match.objects.create(
            league=self.league,
            season=self.season,
            home_club=self.club,
            away_club=self.occupied_club,
            knockout_tie=self.knockout_tie,
            leg=1,
            kickoff=timezone.now(),
            status="SCHEDULED",
        )

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def related_snapshot(self):
        from competitions.models import (
            Competition,
            Season,
            CompetitionEntry,
            CompetitionGroup,
            KnockoutRound,
            KnockoutTie,
        )
        from fixtures.models import Match
        from players.models import Player
        from stadiums.models import Stadium

        models = [
            League,
            Club,
            Player,
            Stadium,
            Competition,
            Season,
            CompetitionEntry,
            CompetitionGroup,
            KnockoutRound,
            KnockoutTie,
            Match,
        ]

        return {
            model._meta.label: list(
                model.objects.order_by("pk").values()
            )
            for model in models
        }

    def database_snapshot(self):
        return {
            "managers": self.manager_snapshot(),
            "related": self.related_snapshot(),
        }

    def assert_only_manager_changed(
        self,
        original,
        changes,
    ):
        for manager in original["managers"]:
            if manager["id"] == self.manager.pk:
                manager.update(changes)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_manager_creation_preserves_competition_data(self):
        original = self.database_snapshot()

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

        manager = Manager.objects.get(
            pk=response.data["id"]
        )

        ManagerCRUDTests.assert_manager_fields(
            self,
            manager,
            self.payload,
        )

        current = self.database_snapshot()

        self.assertEqual(
            len(current["managers"]),
            len(original["managers"]) + 1,
        )

        current["managers"] = [
            item
            for item in current["managers"]
            if item["id"] != manager.pk
        ]

        self.assertEqual(current, original)

    def test_manager_patch_preserves_competition_data(self):
        original = self.database_snapshot()

        response = self.client.patch(
            self.detail_url,
            {"nationality": "German"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.assert_only_manager_changed(
            original,
            {"nationality": "German"},
        )

    def test_manager_put_preserves_competition_data(self):
        from datetime import date

        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["club"] = self.club.pk

        response = self.client.put(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.assert_only_manager_changed(
            original,
            {
                "first_name": payload["first_name"],
                "last_name": payload["last_name"],
                "nationality": payload["nationality"],
                "date_of_birth": date.fromisoformat(
                    payload["date_of_birth"]
                ),
                "appointed_date": date.fromisoformat(
                    payload["appointed_date"]
                ),
                "club_id": self.club.pk,
            },
        )

    def test_manager_reassignment_preserves_fixtures(self):
        original = self.database_snapshot()

        response = self.client.patch(
            self.detail_url,
            {"club": self.other_club.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.assert_only_manager_changed(
            original,
            {"club_id": self.other_club.pk},
        )

    def test_manager_deletion_preserves_competition_data(self):
        original = self.database_snapshot()

        response = self.client.delete(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            204,
        )

        original["managers"] = [
            manager
            for manager in original["managers"]
            if manager["id"] != self.manager.pk
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_bulk_manager_deletion_preserves_competition_data(self):
        original = self.database_snapshot()

        Manager.objects.all().delete()

        original["managers"] = []

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_rejected_manager_reassignment_preserves_all_data(self):
        original = self.database_snapshot()

        response = self.client.patch(
            self.detail_url,
            {
                "club": self.occupied_club.pk,
                "nationality": "German",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn("club", response.data)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_protected_home_club_deletion(self):
        from django.db.models import ProtectedError

        original = self.database_snapshot()

        with self.assertRaises(ProtectedError):
            self.club.delete()

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_protected_away_club_deletion(self):
        from django.db.models import ProtectedError

        original = self.database_snapshot()

        with self.assertRaises(ProtectedError):
            self.occupied_club.delete()

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_protected_league_deletion(self):
        from django.db.models import ProtectedError

        original = self.database_snapshot()

        with self.assertRaises(ProtectedError):
            self.league.delete()

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_protected_club_api_deletion_preserves_data(self):
        from rest_framework.test import APIClient

        original = self.database_snapshot()

        client = APIClient(
            raise_request_exception=False
        )

        response = client.delete(
            f"/api/clubs/{self.club.pk}/"
        )

        self.assertIn(
            response.status_code,
            [400, 409, 500],
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        print(
            "\nProtected club deletion HTTP status:",
            response.status_code,
        )

    def test_protected_league_api_deletion_preserves_data(self):
        from rest_framework.test import APIClient

        original = self.database_snapshot()

        client = APIClient(
            raise_request_exception=False
        )

        response = client.delete(
            f"/api/leagues/{self.league.pk}/"
        )

        self.assertIn(
            response.status_code,
            [400, 409, 500],
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        print(
            "\nProtected league deletion HTTP status:",
            response.status_code,
        )


class ManagerDatabaseConstraintTests(TestCase):

    def setUp(self):
        ManagerClubValidationTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def valid_manager_data(self):
        from datetime import date

        return {
            "first_name": "Database",
            "last_name": "Manager",
            "nationality": "English",
            "date_of_birth": date(1980, 1, 1),
            "appointed_date": date(2025, 1, 1),
            "club_id": self.other_club.pk,
        }

    def assert_rejected_write(
        self,
        operation,
        expected_exception,
        constraint_name=None,
    ):
        from django.db import connection, transaction

        original = self.database_snapshot()

        with self.assertRaises(
            expected_exception
        ) as captured:
            with transaction.atomic():
                operation()

                with connection.cursor() as cursor:
                    cursor.execute(
                        "SET CONSTRAINTS ALL IMMEDIATE"
                    )

        if constraint_name is not None:
            diagnostic = getattr(
                captured.exception.__cause__,
                "diag",
                None,
            )

            self.assertEqual(
                getattr(
                    diagnostic,
                    "constraint_name",
                    None,
                ),
                constraint_name,
            )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_invalid_creation(
        self,
        changes,
        expected_exception,
        constraint_name=None,
    ):
        data = self.valid_manager_data()
        data.update(changes)

        self.assert_rejected_write(
            lambda: Manager.objects.create(**data),
            expected_exception,
            constraint_name,
        )

    def assert_valid_creation(self, changes=None):
        original = self.database_snapshot()

        data = self.valid_manager_data()

        if changes:
            data.update(changes)

        manager = Manager.objects.create(**data)
        manager.refresh_from_db()

        for field, expected in data.items():
            self.assertEqual(
                getattr(manager, field),
                expected,
            )

        current = self.database_snapshot()

        self.assertEqual(
            len(current["managers"]),
            len(original["managers"]) + 1,
        )

        current["managers"] = [
            item
            for item in current["managers"]
            if item["id"] != manager.pk
        ]

        self.assertEqual(current, original)

        return manager

    def test_valid_manager_creation(self):
        manager = self.assert_valid_creation()

        self.other_club.refresh_from_db()

        self.assertEqual(
            self.other_club.manager,
            manager,
        )

    def test_duplicate_primary_key_rejected(self):
        from django.db import IntegrityError

        self.assert_invalid_creation(
            {"id": self.manager.pk},
            IntegrityError,
            "managers_manager_pkey",
        )

    def test_duplicate_club_appointment_rejected(self):
        from django.db import IntegrityError

        self.assert_invalid_creation(
            {"club_id": self.club.pk},
            IntegrityError,
            "managers_manager_club_id_key",
        )

    def test_reassignment_to_occupied_club_rejected(self):
        from django.db import IntegrityError

        self.assert_rejected_write(
            lambda: Manager.objects.filter(
                pk=self.manager.pk
            ).update(
                club_id=self.occupied_club.pk
            ),
            IntegrityError,
            "managers_manager_club_id_key",
        )

    def test_nonexistent_club_foreign_key_rejected(self):
        from django.db import IntegrityError

        missing_club_id = 999999

        self.assertFalse(
            Club.objects.filter(
                pk=missing_club_id
            ).exists()
        )

        self.assert_invalid_creation(
            {"club_id": missing_club_id},
            IntegrityError,
            (
                "managers_manager_club_id_"
                "81b031d9_fk_clubs_club_id"
            ),
        )

    def test_null_club_rejected(self):
        from django.db import IntegrityError

        self.assert_invalid_creation(
            {"club_id": None},
            IntegrityError,
        )

    def test_null_first_name_rejected(self):
        from django.db import IntegrityError

        self.assert_invalid_creation(
            {"first_name": None},
            IntegrityError,
        )

    def test_null_last_name_rejected(self):
        from django.db import IntegrityError

        self.assert_invalid_creation(
            {"last_name": None},
            IntegrityError,
        )

    def test_null_nationality_rejected(self):
        from django.db import IntegrityError

        self.assert_invalid_creation(
            {"nationality": None},
            IntegrityError,
        )

    def test_first_name_exceeding_maximum_length(self):
        from django.db import DataError

        maximum = Manager._meta.get_field(
            "first_name"
        ).max_length

        self.assert_invalid_creation(
            {"first_name": "A" * (maximum + 1)},
            DataError,
        )

    def test_last_name_exceeding_maximum_length(self):
        from django.db import DataError

        maximum = Manager._meta.get_field(
            "last_name"
        ).max_length

        self.assert_invalid_creation(
            {"last_name": "B" * (maximum + 1)},
            DataError,
        )

    def test_nationality_exceeding_maximum_length(self):
        from django.db import DataError

        maximum = Manager._meta.get_field(
            "nationality"
        ).max_length

        self.assert_invalid_creation(
            {"nationality": "C" * (maximum + 1)},
            DataError,
        )

    def test_null_date_of_birth_accepted(self):
        manager = self.assert_valid_creation(
            {"date_of_birth": None}
        )

        self.assertIsNone(
            manager.date_of_birth
        )

    def test_null_appointed_date_accepted(self):
        manager = self.assert_valid_creation(
            {"appointed_date": None}
        )

        self.assertIsNone(
            manager.appointed_date
        )

    def test_replacement_manager_after_deletion(self):
        original_manager_id = self.manager.pk
        original_club_id = self.club.pk

        self.manager.delete()

        replacement = self.assert_valid_creation(
            {"club_id": original_club_id}
        )

        self.assertNotEqual(
            replacement.pk,
            original_manager_id,
        )

        self.assertFalse(
            Manager.objects.filter(
                pk=original_manager_id
            ).exists()
        )

        self.club.refresh_from_db()

        self.assertEqual(
            self.club.manager,
            replacement,
        )

    def test_failed_database_write_preserves_records(self):
        from django.db import IntegrityError

        self.assert_rejected_write(
            lambda: Manager.objects.filter(
                pk=self.manager.pk
            ).update(
                club_id=self.occupied_club.pk,
                first_name="Unexpected",
                nationality="German",
            ),
            IntegrityError,
            "managers_manager_club_id_key",
        )


class ManagerValidationConsistencyTests(TestCase):

    def setUp(self):
        ManagerClubValidationTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def valid_manager_data(self):
        return ManagerDatabaseConstraintTests.valid_manager_data(
            self
        )

    def build_manager(self, changes=None):
        data = self.valid_manager_data()

        if changes:
            data.update(changes)

        return Manager(**data)

    def assert_model_rejected(self, changes, field):
        from django.core.exceptions import ValidationError

        original = self.database_snapshot()
        manager = self.build_manager(changes)

        with self.assertRaises(ValidationError) as captured:
            manager.full_clean()

        self.assertIn(
            field,
            captured.exception.message_dict,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_model_accepted(self, changes=None):
        original = self.database_snapshot()

        manager = self.build_manager(changes)
        manager.full_clean()

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_serializer_rejected(self, changes, field):
        from managers.serializers import ManagerSerializer

        original = self.database_snapshot()

        payload = self.payload.copy()
        payload.update(changes)

        serializer = ManagerSerializer(data=payload)

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            field,
            serializer.errors,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_orm_accepted(self, changes):
        return ManagerDatabaseConstraintTests.assert_valid_creation(
            self,
            changes,
        )

    def test_valid_model_passes_full_clean(self):
        self.assert_model_accepted()

    def test_empty_required_model_fields_rejected(self):
        for field in [
            "first_name",
            "last_name",
            "nationality",
        ]:
            with self.subTest(field=field):
                self.assert_model_rejected(
                    {field: ""},
                    field,
                )

    def test_excessive_model_text_lengths_rejected(self):
        for field in [
            "first_name",
            "last_name",
            "nationality",
        ]:
            with self.subTest(field=field):
                maximum = Manager._meta.get_field(
                    field
                ).max_length

                self.assert_model_rejected(
                    {field: "A" * (maximum + 1)},
                    field,
                )

    def test_duplicate_club_assignment_rejected(self):
        self.assert_model_rejected(
            {"club_id": self.club.pk},
            "club",
        )

    def test_nonexistent_club_rejected(self):
        self.assert_model_rejected(
            {"club_id": 999999},
            "club",
        )

    def test_null_optional_dates_accepted(self):
        self.assert_model_accepted(
            {
                "date_of_birth": None,
                "appointed_date": None,
            }
        )

    def test_model_accepts_future_birth_date(self):
        from datetime import timedelta
        from django.utils import timezone

        future = timezone.localdate() + timedelta(days=30)

        self.assert_model_accepted(
            {
                "date_of_birth": future,
                "appointed_date": None,
            }
        )

    def test_serializer_rejects_future_birth_date(self):
        from datetime import timedelta
        from django.utils import timezone

        future = timezone.localdate() + timedelta(days=30)

        self.assert_serializer_rejected(
            {
                "date_of_birth": future.isoformat(),
                "appointed_date": None,
            },
            "date_of_birth",
        )

    def test_model_accepts_appointment_before_birth(self):
        from datetime import date

        self.assert_model_accepted(
            {
                "date_of_birth": date(1980, 1, 1),
                "appointed_date": date(1979, 1, 1),
            }
        )

    def test_serializer_rejects_appointment_before_birth(self):
        self.assert_serializer_rejected(
            {
                "date_of_birth": "1980-01-01",
                "appointed_date": "1979-01-01",
            },
            "appointed_date",
        )

    def test_model_accepts_whitespace_only_text(self):
        for field in [
            "first_name",
            "last_name",
            "nationality",
        ]:
            with self.subTest(field=field):
                self.assert_model_accepted(
                    {field: "   "}
                )

    def test_serializer_rejects_whitespace_only_text(self):
        for field in [
            "first_name",
            "last_name",
            "nationality",
        ]:
            with self.subTest(field=field):
                self.assert_serializer_rejected(
                    {field: "   "},
                    field,
                )

    def test_direct_orm_accepts_empty_required_text(self):
        manager = self.assert_orm_accepted(
            {
                "first_name": "",
                "last_name": "",
                "nationality": "",
            }
        )

        self.assertEqual(manager.first_name, "")
        self.assertEqual(manager.last_name, "")
        self.assertEqual(manager.nationality, "")

    def test_direct_orm_accepts_future_birth_date(self):
        from datetime import timedelta
        from django.utils import timezone

        future = timezone.localdate() + timedelta(days=30)

        manager = self.assert_orm_accepted(
            {
                "date_of_birth": future,
                "appointed_date": None,
            }
        )

        self.assertEqual(
            manager.date_of_birth,
            future,
        )

    def test_direct_orm_accepts_invalid_appointment_chronology(self):
        from datetime import date

        manager = self.assert_orm_accepted(
            {
                "date_of_birth": date(1980, 1, 1),
                "appointed_date": date(1979, 1, 1),
            }
        )

        self.assertLess(
            manager.appointed_date,
            manager.date_of_birth,
        )

    def test_direct_orm_update_bypasses_business_validation(self):
        from datetime import timedelta
        from django.utils import timezone

        original = self.database_snapshot()

        future = timezone.localdate() + timedelta(days=30)

        updated = Manager.objects.filter(
            pk=self.manager.pk
        ).update(
            first_name="",
            nationality="   ",
            date_of_birth=future,
        )

        self.assertEqual(updated, 1)

        for manager in original["managers"]:
            if manager["id"] == self.manager.pk:
                manager.update(
                    {
                        "first_name": "",
                        "nationality": "   ",
                        "date_of_birth": future,
                    }
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.manager.refresh_from_db()

        self.assertEqual(self.manager.first_name, "")
        self.assertEqual(self.manager.nationality, "   ")
        self.assertEqual(self.manager.date_of_birth, future)

        self.assertLess(
            self.manager.appointed_date,
            self.manager.date_of_birth,
        )


class ManagerValidationConsistencyTests(TestCase):

    def setUp(self):
        ManagerClubValidationTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def valid_manager_data(self):
        return ManagerDatabaseConstraintTests.valid_manager_data(
            self
        )

    def build_manager(self, changes=None):
        data = self.valid_manager_data()

        if changes:
            data.update(changes)

        return Manager(**data)

    def assert_model_rejected(self, changes, field):
        from django.core.exceptions import ValidationError

        original = self.database_snapshot()
        manager = self.build_manager(changes)

        with self.assertRaises(ValidationError) as captured:
            manager.full_clean()

        self.assertIn(
            field,
            captured.exception.message_dict,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_model_accepted(self, changes=None):
        original = self.database_snapshot()

        manager = self.build_manager(changes)
        manager.full_clean()

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_serializer_rejected(self, changes, field):
        from managers.serializers import ManagerSerializer

        original = self.database_snapshot()

        payload = self.payload.copy()
        payload.update(changes)

        serializer = ManagerSerializer(data=payload)

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            field,
            serializer.errors,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_orm_accepted(self, changes):
        return ManagerDatabaseConstraintTests.assert_valid_creation(
            self,
            changes,
        )

    def test_valid_model_passes_full_clean(self):
        self.assert_model_accepted()

    def test_empty_required_model_fields_rejected(self):
        for field in [
            "first_name",
            "last_name",
            "nationality",
        ]:
            with self.subTest(field=field):
                self.assert_model_rejected(
                    {field: ""},
                    field,
                )

    def test_excessive_model_text_lengths_rejected(self):
        for field in [
            "first_name",
            "last_name",
            "nationality",
        ]:
            with self.subTest(field=field):
                maximum = Manager._meta.get_field(
                    field
                ).max_length

                self.assert_model_rejected(
                    {field: "A" * (maximum + 1)},
                    field,
                )

    def test_duplicate_club_assignment_rejected(self):
        self.assert_model_rejected(
            {"club_id": self.club.pk},
            "club",
        )

    def test_nonexistent_club_rejected(self):
        self.assert_model_rejected(
            {"club_id": 999999},
            "club",
        )

    def test_null_optional_dates_accepted(self):
        self.assert_model_accepted(
            {
                "date_of_birth": None,
                "appointed_date": None,
            }
        )

    def test_model_accepts_future_birth_date(self):
        from datetime import timedelta
        from django.utils import timezone

        future = timezone.localdate() + timedelta(days=30)

        self.assert_model_accepted(
            {
                "date_of_birth": future,
                "appointed_date": None,
            }
        )

    def test_serializer_rejects_future_birth_date(self):
        from datetime import timedelta
        from django.utils import timezone

        future = timezone.localdate() + timedelta(days=30)

        self.assert_serializer_rejected(
            {
                "date_of_birth": future.isoformat(),
                "appointed_date": None,
            },
            "date_of_birth",
        )

    def test_model_accepts_appointment_before_birth(self):
        from datetime import date

        self.assert_model_accepted(
            {
                "date_of_birth": date(1980, 1, 1),
                "appointed_date": date(1979, 1, 1),
            }
        )

    def test_serializer_rejects_appointment_before_birth(self):
        self.assert_serializer_rejected(
            {
                "date_of_birth": "1980-01-01",
                "appointed_date": "1979-01-01",
            },
            "appointed_date",
        )

    def test_model_accepts_whitespace_only_text(self):
        for field in [
            "first_name",
            "last_name",
            "nationality",
        ]:
            with self.subTest(field=field):
                self.assert_model_accepted(
                    {field: "   "}
                )

    def test_serializer_rejects_whitespace_only_text(self):
        for field in [
            "first_name",
            "last_name",
            "nationality",
        ]:
            with self.subTest(field=field):
                self.assert_serializer_rejected(
                    {field: "   "},
                    field,
                )

    def test_direct_orm_accepts_empty_required_text(self):
        manager = self.assert_orm_accepted(
            {
                "first_name": "",
                "last_name": "",
                "nationality": "",
            }
        )

        self.assertEqual(manager.first_name, "")
        self.assertEqual(manager.last_name, "")
        self.assertEqual(manager.nationality, "")

    def test_direct_orm_accepts_future_birth_date(self):
        from datetime import timedelta
        from django.utils import timezone

        future = timezone.localdate() + timedelta(days=30)

        manager = self.assert_orm_accepted(
            {
                "date_of_birth": future,
                "appointed_date": None,
            }
        )

        self.assertEqual(
            manager.date_of_birth,
            future,
        )

    def test_direct_orm_accepts_invalid_appointment_chronology(self):
        from datetime import date

        manager = self.assert_orm_accepted(
            {
                "date_of_birth": date(1980, 1, 1),
                "appointed_date": date(1979, 1, 1),
            }
        )

        self.assertLess(
            manager.appointed_date,
            manager.date_of_birth,
        )

    def test_direct_orm_update_bypasses_business_validation(self):
        from datetime import timedelta
        from django.utils import timezone

        original = self.database_snapshot()

        future = timezone.localdate() + timedelta(days=30)

        updated = Manager.objects.filter(
            pk=self.manager.pk
        ).update(
            first_name="",
            nationality="   ",
            date_of_birth=future,
        )

        self.assertEqual(updated, 1)

        for manager in original["managers"]:
            if manager["id"] == self.manager.pk:
                manager.update(
                    {
                        "first_name": "",
                        "nationality": "   ",
                        "date_of_birth": future,
                    }
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.manager.refresh_from_db()

        self.assertEqual(self.manager.first_name, "")
        self.assertEqual(self.manager.nationality, "   ")
        self.assertEqual(self.manager.date_of_birth, future)

        self.assertLess(
            self.manager.appointed_date,
            self.manager.date_of_birth,
        )


class ManagerBulkOperationTests(TestCase):

    def setUp(self):
        ManagerLeagueFilteringTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def valid_manager_data(self):
        return ManagerDatabaseConstraintTests.valid_manager_data(
            self
        )

    def build_manager(self, club, changes=None):
        data = self.valid_manager_data()
        data["club_id"] = club.pk

        if changes:
            data.update(changes)

        return Manager(**data)

    def assert_rejected_write(
        self,
        operation,
        expected_exception,
        constraint_name=None,
    ):
        return ManagerDatabaseConstraintTests.assert_rejected_write(
            self,
            operation,
            expected_exception,
            constraint_name,
        )

    def assert_bulk_created(self, managers):
        original = self.database_snapshot()

        created = Manager.objects.bulk_create(managers)

        created_ids = []

        for manager in created:
            self.assertIsNotNone(manager.pk)
            manager.refresh_from_db()
            created_ids.append(manager.pk)

        self.assertEqual(
            len(created_ids),
            len(set(created_ids)),
        )

        current = self.database_snapshot()

        self.assertEqual(
            len(current["managers"]),
            len(original["managers"]) + len(managers),
        )

        current["managers"] = [
            item
            for item in current["managers"]
            if item["id"] not in created_ids
        ]

        self.assertEqual(current, original)

        return created

    def assert_bulk_updated(
        self,
        managers,
        fields,
        expected_changes,
    ):
        original = self.database_snapshot()

        updated = Manager.objects.bulk_update(
            managers,
            fields,
        )

        self.assertEqual(updated, len(managers))

        for item in original["managers"]:
            if item["id"] in expected_changes:
                item.update(
                    expected_changes[item["id"]]
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_bulk_creation_with_distinct_clubs(self):
        created = self.assert_bulk_created(
            [
                self.build_manager(self.other_club),
                self.build_manager(self.unmanaged_club),
            ]
        )

        self.assertEqual(
            created[0].club_id,
            self.other_club.pk,
        )

        self.assertEqual(
            created[1].club_id,
            self.unmanaged_club.pk,
        )

    def test_bulk_creation_duplicate_club_rejected(self):
        from django.db import IntegrityError

        managers = [
            self.build_manager(self.other_club),
            self.build_manager(self.other_club),
        ]

        self.assert_rejected_write(
            lambda: Manager.objects.bulk_create(managers),
            IntegrityError,
            "managers_manager_club_id_key",
        )

    def test_bulk_creation_occupied_club_rejected(self):
        from django.db import IntegrityError

        managers = [
            self.build_manager(self.other_club),
            self.build_manager(self.club),
        ]

        self.assert_rejected_write(
            lambda: Manager.objects.bulk_create(managers),
            IntegrityError,
            "managers_manager_club_id_key",
        )

    def test_bulk_creation_nonexistent_club_rejected(self):
        from django.db import IntegrityError

        managers = [
            self.build_manager(self.other_club),
            self.build_manager(
                self.unmanaged_club,
                {"club_id": 999999},
            ),
        ]

        self.assert_rejected_write(
            lambda: Manager.objects.bulk_create(managers),
            IntegrityError,
            (
                "managers_manager_club_id_"
                "81b031d9_fk_clubs_club_id"
            ),
        )

    def test_bulk_creation_null_club_rejected(self):
        from django.db import IntegrityError

        managers = [
            self.build_manager(self.other_club),
            self.build_manager(
                self.unmanaged_club,
                {"club_id": None},
            ),
        ]

        self.assert_rejected_write(
            lambda: Manager.objects.bulk_create(managers),
            IntegrityError,
        )

    def test_bulk_creation_excessive_length_rejected(self):
        from django.db import DataError

        maximum = Manager._meta.get_field(
            "first_name"
        ).max_length

        managers = [
            self.build_manager(self.other_club),
            self.build_manager(
                self.unmanaged_club,
                {"first_name": "A" * (maximum + 1)},
            ),
        ]

        self.assert_rejected_write(
            lambda: Manager.objects.bulk_create(managers),
            DataError,
        )

    def test_bulk_creation_accepts_empty_required_text(self):
        created = self.assert_bulk_created(
            [
                self.build_manager(
                    self.other_club,
                    {
                        "first_name": "",
                        "last_name": "",
                        "nationality": "",
                    },
                ),
                self.build_manager(self.unmanaged_club),
            ]
        )

        self.assertEqual(created[0].first_name, "")
        self.assertEqual(created[0].last_name, "")
        self.assertEqual(created[0].nationality, "")

    def test_bulk_creation_accepts_future_birth_date(self):
        from datetime import timedelta
        from django.utils import timezone

        future = timezone.localdate() + timedelta(days=30)

        created = self.assert_bulk_created(
            [
                self.build_manager(
                    self.other_club,
                    {
                        "date_of_birth": future,
                        "appointed_date": None,
                    },
                ),
                self.build_manager(self.unmanaged_club),
            ]
        )

        self.assertEqual(
            created[0].date_of_birth,
            future,
        )

    def test_bulk_creation_accepts_invalid_chronology(self):
        from datetime import date

        created = self.assert_bulk_created(
            [
                self.build_manager(
                    self.other_club,
                    {
                        "date_of_birth": date(1980, 1, 1),
                        "appointed_date": date(1979, 1, 1),
                    },
                ),
                self.build_manager(self.unmanaged_club),
            ]
        )

        self.assertLess(
            created[0].appointed_date,
            created[0].date_of_birth,
        )

    def test_valid_bulk_update(self):
        self.manager.nationality = "German"
        self.other_manager.nationality = "French"

        self.assert_bulk_updated(
            [self.manager, self.other_manager],
            ["nationality"],
            {
                self.manager.pk: {
                    "nationality": "German",
                },
                self.other_manager.pk: {
                    "nationality": "French",
                },
            },
        )

    def test_bulk_update_duplicate_club_rejected(self):
        from django.db import IntegrityError

        self.manager.club_id = self.other_club.pk
        self.other_manager.club_id = self.other_club.pk

        self.assert_rejected_write(
            lambda: Manager.objects.bulk_update(
                [self.manager, self.other_manager],
                ["club"],
            ),
            IntegrityError,
            "managers_manager_club_id_key",
        )

    def test_bulk_update_nonexistent_club_rejected(self):
        from django.db import IntegrityError

        self.manager.club_id = self.other_club.pk
        self.other_manager.club_id = 999999

        self.assert_rejected_write(
            lambda: Manager.objects.bulk_update(
                [self.manager, self.other_manager],
                ["club"],
            ),
            IntegrityError,
            (
                "managers_manager_club_id_"
                "81b031d9_fk_clubs_club_id"
            ),
        )

    def test_bulk_update_accepts_future_birth_date(self):
        from datetime import timedelta
        from django.utils import timezone

        future = timezone.localdate() + timedelta(days=30)

        self.manager.date_of_birth = future
        self.manager.appointed_date = None

        self.assert_bulk_updated(
            [self.manager],
            ["date_of_birth", "appointed_date"],
            {
                self.manager.pk: {
                    "date_of_birth": future,
                    "appointed_date": None,
                },
            },
        )

    def test_bulk_update_accepts_invalid_chronology(self):
        from datetime import date

        birth = date(1980, 1, 1)
        appointment = date(1979, 1, 1)

        self.manager.date_of_birth = birth
        self.manager.appointed_date = appointment

        self.assert_bulk_updated(
            [self.manager],
            ["date_of_birth", "appointed_date"],
            {
                self.manager.pk: {
                    "date_of_birth": birth,
                    "appointed_date": appointment,
                },
            },
        )

    def test_queryset_update_duplicate_club_rejected(self):
        from django.db import IntegrityError

        self.assert_rejected_write(
            lambda: Manager.objects.filter(
                pk__in=[
                    self.manager.pk,
                    self.other_manager.pk,
                ]
            ).update(
                club_id=self.other_club.pk,
            ),
            IntegrityError,
            "managers_manager_club_id_key",
        )

    def test_failed_multi_batch_creation_rolls_back(self):
        from django.db import IntegrityError, transaction

        original = self.database_snapshot()

        managers = [
            self.build_manager(self.other_club),
            self.build_manager(self.unmanaged_club),
            self.build_manager(self.club),
        ]

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Manager.objects.bulk_create(
                    managers,
                    batch_size=1,
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.assertFalse(
            Manager.objects.filter(
                club_id__in=[
                    self.other_club.pk,
                    self.unmanaged_club.pk,
                ]
            ).exists()
        )

from django.test import TransactionTestCase


class ManagerTransactionTests(TransactionTestCase):

    def setUp(self):
        ManagerLeagueFilteringTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def valid_manager_data(self):
        return ManagerDatabaseConstraintTests.valid_manager_data(
            self
        )

    def create_manager(self, club=None):
        data = self.valid_manager_data()

        if club is not None:
            data["club_id"] = club.pk

        return Manager.objects.create(**data)

    def assert_manager_changes(self, original, changes):
        for item in original["managers"]:
            if item["id"] == self.manager.pk:
                item.update(changes)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_successful_creation_transaction_commits(self):
        from django.db import transaction

        original = self.database_snapshot()

        with transaction.atomic():
            manager = self.create_manager()

        self.assertTrue(
            Manager.objects.filter(
                pk=manager.pk
            ).exists()
        )

        current = self.database_snapshot()

        self.assertEqual(
            len(current["managers"]),
            len(original["managers"]) + 1,
        )

        current["managers"] = [
            item
            for item in current["managers"]
            if item["id"] != manager.pk
        ]

        self.assertEqual(current, original)

    def test_failed_creation_transaction_rolls_back(self):
        from django.db import transaction

        original = self.database_snapshot()

        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.create_manager()

                raise RuntimeError(
                    "Simulated creation failure"
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_successful_update_transaction_commits(self):
        from django.db import transaction

        original = self.database_snapshot()

        with transaction.atomic():
            self.manager.first_name = "Updated"
            self.manager.nationality = "German"

            self.manager.save()

        self.assert_manager_changes(
            original,
            {
                "first_name": "Updated",
                "nationality": "German",
            },
        )

    def test_failed_update_transaction_rolls_back(self):
        from django.db import transaction

        original = self.database_snapshot()

        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.manager.first_name = "Unexpected"
                self.manager.nationality = "German"

                self.manager.save()

                raise RuntimeError(
                    "Simulated update failure"
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_successful_club_reassignment_commits(self):
        from django.db import transaction

        original = self.database_snapshot()

        with transaction.atomic():
            self.manager.club = self.other_club
            self.manager.save()

        self.assert_manager_changes(
            original,
            {"club_id": self.other_club.pk},
        )

        self.club.refresh_from_db()
        self.other_club.refresh_from_db()

        self.assertFalse(
            hasattr(self.club, "manager")
        )

        self.assertEqual(
            self.other_club.manager.pk,
            self.manager.pk,
        )

    def test_failed_club_reassignment_rolls_back(self):
        from django.db import transaction

        original = self.database_snapshot()

        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.manager.club = self.other_club
                self.manager.save()

                raise RuntimeError(
                    "Simulated reassignment failure"
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.manager.refresh_from_db()
        self.club.refresh_from_db()
        self.other_club.refresh_from_db()

        self.assertEqual(
            self.manager.club_id,
            self.club.pk,
        )

        self.assertEqual(
            self.club.manager.pk,
            self.manager.pk,
        )

        self.assertFalse(
            hasattr(self.other_club, "manager")
        )

    def test_successful_deletion_transaction_commits(self):
        from django.db import transaction

        original = self.database_snapshot()
        manager_id = self.manager.pk

        with transaction.atomic():
            self.manager.delete()

        original["managers"] = [
            item
            for item in original["managers"]
            if item["id"] != manager_id
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.assertFalse(
            Manager.objects.filter(
                pk=manager_id
            ).exists()
        )

    def test_failed_deletion_transaction_rolls_back(self):
        from django.db import transaction

        original = self.database_snapshot()
        manager_id = self.manager.pk

        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.manager.delete()

                raise RuntimeError(
                    "Simulated deletion failure"
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.assertTrue(
            Manager.objects.filter(
                pk=manager_id
            ).exists()
        )

        self.club.refresh_from_db()

        self.assertEqual(
            self.club.manager.pk,
            manager_id,
        )

    def test_multiple_writes_rollback_on_unique_violation(self):
        from django.db import IntegrityError, transaction

        original = self.database_snapshot()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.manager.nationality = "German"
                self.manager.save()

                self.create_manager(self.other_club)

                self.create_manager(self.club)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_deferred_foreign_key_failure_rolls_back(self):
        from django.db import IntegrityError, transaction

        original = self.database_snapshot()

        with self.assertRaises(IntegrityError) as captured:
            with transaction.atomic():
                self.manager.nationality = "German"
                self.manager.save()

                data = self.valid_manager_data()
                data["club_id"] = 999999

                Manager.objects.create(**data)

        diagnostic = getattr(
            captured.exception.__cause__,
            "diag",
            None,
        )

        self.assertEqual(
            getattr(diagnostic, "constraint_name", None),
            (
                "managers_manager_club_id_"
                "81b031d9_fk_clubs_club_id"
            ),
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_nested_transaction_savepoint_recovery(self):
        from django.db import IntegrityError, transaction

        original = self.database_snapshot()

        with transaction.atomic():
            self.manager.nationality = "German"
            self.manager.save()

            with self.assertRaises(IntegrityError):
                with transaction.atomic():
                    self.create_manager(self.other_club)
                    self.create_manager(self.club)

            self.manager.first_name = "Recovered"
            self.manager.save()

        self.assert_manager_changes(
            original,
            {
                "nationality": "German",
                "first_name": "Recovered",
            },
        )

        self.assertFalse(
            Manager.objects.filter(
                club_id=self.other_club.pk
            ).exists()
        )

    def test_standalone_multi_batch_creation_rollback(self):
        from django.db import IntegrityError, connection

        original = self.database_snapshot()

        self.assertTrue(
            connection.get_autocommit()
        )

        managers = []

        for club in [
            self.other_club,
            self.unmanaged_club,
            self.club,
        ]:
            data = self.valid_manager_data()
            data["club_id"] = club.pk

            managers.append(Manager(**data))

        with self.assertRaises(IntegrityError):
            Manager.objects.bulk_create(
                managers,
                batch_size=1,
            )

        self.assertTrue(
            connection.get_autocommit()
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.assertFalse(
            Manager.objects.filter(
                club_id__in=[
                    self.other_club.pk,
                    self.unmanaged_club.pk,
                ]
            ).exists()
        )


class ManagerConcurrentCreationTests(TransactionTestCase):

    def setUp(self):
        ManagerLeagueFilteringTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def build_payload(self, club_id, first_name, changes=None):
        payload = self.payload.copy()

        payload.update(
            {
                "club": club_id,
                "first_name": first_name,
            }
        )

        if changes:
            payload.update(changes)

        return payload

    def execute_concurrent_requests(self, payloads):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections, connections
        from rest_framework.test import APIClient

        barrier = Barrier(len(payloads))

        def worker(payload):
            close_old_connections()

            try:
                client = APIClient(
                    raise_request_exception=False
                )

                barrier.wait(timeout=15)

                response = client.post(
                    self.list_url,
                    payload,
                    format="json",
                )

                return {
                    "status": response.status_code,
                    "data": getattr(response, "data", None),
                    "payload": payload,
                }

            finally:
                connections.close_all()

        with ThreadPoolExecutor(
            max_workers=len(payloads)
        ) as executor:

            futures = [
                executor.submit(worker, payload)
                for payload in payloads
            ]

            return [
                future.result(timeout=30)
                for future in futures
            ]

    def assert_creation_results(
        self,
        original,
        results,
        expected_statuses,
    ):
        statuses = [
            result["status"]
            for result in results
        ]

        self.assertCountEqual(
            statuses,
            expected_statuses,
            results,
        )

        successful = [
            result
            for result in results
            if result["status"] == 201
        ]

        created_ids = []

        for result in successful:
            manager = Manager.objects.get(
                pk=result["data"]["id"]
            )

            ManagerCRUDTests.assert_manager_fields(
                self,
                manager,
                result["payload"],
            )

            created_ids.append(manager.pk)

        self.assertEqual(
            len(created_ids),
            len(set(created_ids)),
        )

        current = self.database_snapshot()

        self.assertEqual(
            len(current["managers"]),
            len(original["managers"]) + len(successful),
        )

        current["managers"] = [
            item
            for item in current["managers"]
            if item["id"] not in created_ids
        ]

        self.assertEqual(current, original)

    def test_concurrent_creation_different_clubs(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_payload(
                    self.other_club.pk,
                    "Manager A",
                ),
                self.build_payload(
                    self.unmanaged_club.pk,
                    "Manager B",
                ),
            ]
        )

        self.assert_creation_results(
            original,
            results,
            [201, 201],
        )

    def test_concurrent_creation_same_club(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_payload(
                    self.other_club.pk,
                    "Manager A",
                ),
                self.build_payload(
                    self.other_club.pk,
                    "Manager B",
                ),
            ]
        )

        self.assert_creation_results(
            original,
            results,
            [201, 400],
        )

        self.assertEqual(
            Manager.objects.filter(
                club=self.other_club
            ).count(),
            1,
        )

    def test_three_concurrent_requests_same_club(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_payload(
                    self.other_club.pk,
                    name,
                )
                for name in [
                    "Manager A",
                    "Manager B",
                    "Manager C",
                ]
            ]
        )

        self.assert_creation_results(
            original,
            results,
            [201, 400, 400],
        )

        self.assertEqual(
            Manager.objects.filter(
                club=self.other_club
            ).count(),
            1,
        )

    def test_concurrent_creation_occupied_club(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_payload(
                    self.club.pk,
                    "Manager A",
                ),
                self.build_payload(
                    self.club.pk,
                    "Manager B",
                ),
            ]
        )

        self.assert_creation_results(
            original,
            results,
            [400, 400],
        )

    def test_concurrent_valid_and_nonexistent_club(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_payload(
                    self.other_club.pk,
                    "Valid Manager",
                ),
                self.build_payload(
                    999999,
                    "Invalid Manager",
                ),
            ]
        )

        self.assert_creation_results(
            original,
            results,
            [201, 400],
        )

    def test_concurrent_valid_and_invalid_birth_date(self):
        from datetime import timedelta
        from django.utils import timezone

        original = self.database_snapshot()

        future = timezone.localdate() + timedelta(days=30)

        results = self.execute_concurrent_requests(
            [
                self.build_payload(
                    self.other_club.pk,
                    "Valid Manager",
                ),
                self.build_payload(
                    self.unmanaged_club.pk,
                    "Invalid Manager",
                    {
                        "date_of_birth": future.isoformat(),
                        "appointed_date": None,
                    },
                ),
            ]
        )

        self.assert_creation_results(
            original,
            results,
            [201, 400],
        )

    def test_concurrent_valid_and_invalid_chronology(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_payload(
                    self.other_club.pk,
                    "Valid Manager",
                ),
                self.build_payload(
                    self.unmanaged_club.pk,
                    "Invalid Manager",
                    {
                        "date_of_birth": "1980-01-01",
                        "appointed_date": "1979-01-01",
                    },
                ),
            ]
        )

        self.assert_creation_results(
            original,
            results,
            [201, 400],
        )

    def test_same_club_after_serializer_validation(self):
        from threading import Barrier
        from unittest.mock import patch
        from managers.views import ManagerViewSet

        original = self.database_snapshot()

        save_barrier = Barrier(2)

        original_perform_create = (
            ManagerViewSet.perform_create
        )

        def synchronized_create(view, serializer):
            save_barrier.wait(timeout=15)

            return original_perform_create(
                view,
                serializer,
            )

        with patch.object(
            ManagerViewSet,
            "perform_create",
            synchronized_create,
        ):
            results = self.execute_concurrent_requests(
                [
                    self.build_payload(
                        self.other_club.pk,
                        "Manager A",
                    ),
                    self.build_payload(
                        self.other_club.pk,
                        "Manager B",
                    ),
                ]
            )

        self.assert_creation_results(
            original,
            results,
            [201, 400],
        )

        self.assertEqual(
            Manager.objects.filter(
                club=self.other_club
            ).count(),
            1,
        )


class ManagerConcurrentUpdateTests(TransactionTestCase):

    def setUp(self):
        ManagerLeagueFilteringTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def manager_url(self, manager):
        return f"{self.list_url}{manager.pk}/"

    def execute_concurrent_updates(self, requests):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections, connections
        from rest_framework.test import APIClient

        barrier = Barrier(len(requests))

        def worker(request):
            close_old_connections()

            try:
                client = APIClient(
                    raise_request_exception=False
                )

                barrier.wait(timeout=15)

                response = client.patch(
                    request["url"],
                    request["payload"],
                    format="json",
                )

                return {
                    "status": response.status_code,
                    "data": getattr(response, "data", None),
                    "request": request,
                }

            finally:
                connections.close_all()

        with ThreadPoolExecutor(
            max_workers=len(requests)
        ) as executor:

            futures = [
                executor.submit(worker, request)
                for request in requests
            ]

            return [
                future.result(timeout=30)
                for future in futures
            ]

    def build_request(self, manager, payload):
        return {
            "url": self.manager_url(manager),
            "payload": payload,
            "manager_id": manager.pk,
        }

    def assert_statuses(self, results, expected):
        self.assertCountEqual(
            [
                result["status"]
                for result in results
            ],
            expected,
            results,
        )

    def assert_database_changes(self, original, changes):
        for item in original["managers"]:
            if item["id"] in changes:
                item.update(
                    changes[item["id"]]
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_concurrent_updates_different_managers(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates(
            [
                self.build_request(
                    self.manager,
                    {"nationality": "German"},
                ),
                self.build_request(
                    self.other_manager,
                    {"nationality": "French"},
                ),
            ]
        )

        self.assert_statuses(results, [200, 200])

        self.assert_database_changes(
            original,
            {
                self.manager.pk: {
                    "nationality": "German",
                },
                self.other_manager.pk: {
                    "nationality": "French",
                },
            },
        )

    def test_concurrent_updates_different_fields(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates(
            [
                self.build_request(
                    self.manager,
                    {"first_name": "Updated"},
                ),
                self.build_request(
                    self.manager,
                    {"nationality": "German"},
                ),
            ]
        )

        self.assert_statuses(results, [200, 200])

        self.assert_database_changes(
            original,
            {
                self.manager.pk: {
                    "first_name": "Updated",
                    "nationality": "German",
                },
            },
        )

    def test_concurrent_updates_same_field(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates(
            [
                self.build_request(
                    self.manager,
                    {"nationality": "German"},
                ),
                self.build_request(
                    self.manager,
                    {"nationality": "French"},
                ),
            ]
        )

        self.assert_statuses(results, [200, 200])

        self.manager.refresh_from_db()

        self.assertIn(
            self.manager.nationality,
            ["German", "French"],
        )

        self.assert_database_changes(
            original,
            {
                self.manager.pk: {
                    "nationality": self.manager.nationality,
                },
            },
        )

    def test_concurrent_update_and_reassignment(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates(
            [
                self.build_request(
                    self.manager,
                    {"nationality": "German"},
                ),
                self.build_request(
                    self.manager,
                    {"club": self.other_club.pk},
                ),
            ]
        )

        self.assert_statuses(results, [200, 200])

        self.assert_database_changes(
            original,
            {
                self.manager.pk: {
                    "nationality": "German",
                    "club_id": self.other_club.pk,
                },
            },
        )

    def test_concurrent_reassignment_different_clubs(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates(
            [
                self.build_request(
                    self.manager,
                    {"club": self.other_club.pk},
                ),
                self.build_request(
                    self.other_manager,
                    {"club": self.unmanaged_club.pk},
                ),
            ]
        )

        self.assert_statuses(results, [200, 200])

        self.assert_database_changes(
            original,
            {
                self.manager.pk: {
                    "club_id": self.other_club.pk,
                },
                self.other_manager.pk: {
                    "club_id": self.unmanaged_club.pk,
                },
            },
        )

    def test_concurrent_reassignment_same_club(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates(
            [
                self.build_request(
                    self.manager,
                    {"club": self.other_club.pk},
                ),
                self.build_request(
                    self.other_manager,
                    {"club": self.other_club.pk},
                ),
            ]
        )

        self.assert_statuses(results, [200, 400])

        successful = next(
            result
            for result in results
            if result["status"] == 200
        )

        manager_id = successful["request"]["manager_id"]

        self.assert_database_changes(
            original,
            {
                manager_id: {
                    "club_id": self.other_club.pk,
                },
            },
        )

        self.assertEqual(
            Manager.objects.filter(
                club=self.other_club
            ).count(),
            1,
        )

    def test_concurrent_valid_and_invalid_updates(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates(
            [
                self.build_request(
                    self.manager,
                    {"nationality": "German"},
                ),
                self.build_request(
                    self.manager,
                    {
                        "first_name": "",
                        "nationality": "French",
                    },
                ),
            ]
        )

        self.assert_statuses(results, [200, 400])

        self.assert_database_changes(
            original,
            {
                self.manager.pk: {
                    "nationality": "German",
                },
            },
        )

    def test_concurrent_conflicting_date_updates(self):
        from datetime import date

        original = self.database_snapshot()

        results = self.execute_concurrent_updates(
            [
                self.build_request(
                    self.manager,
                    {"date_of_birth": "2000-01-01"},
                ),
                self.build_request(
                    self.manager,
                    {"appointed_date": "1990-01-01"},
                ),
            ]
        )

        self.assert_statuses(results, [200, 400])

        successful = next(
            result
            for result in results
            if result["status"] == 200
        )

        changes = {
            field: date.fromisoformat(value)
            for field, value in
            successful["request"]["payload"].items()
        }

        self.assert_database_changes(
            original,
            {
                self.manager.pk: changes,
            },
        )

        self.manager.refresh_from_db()

        self.assertLessEqual(
            self.manager.date_of_birth,
            self.manager.appointed_date,
        )


class ManagerConcurrentDeletionTests(TransactionTestCase):

    def setUp(self):
        ManagerLeagueFilteringTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def build_request(self, method, manager_id, payload=None):
        return {
            "method": method,
            "url": f"{self.list_url}{manager_id}/",
            "manager_id": manager_id,
            "payload": payload or {},
        }

    def execute_concurrent_requests(self, requests):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections, connections
        from rest_framework.test import APIClient

        barrier = Barrier(len(requests))

        def worker(request):
            close_old_connections()

            try:
                client = APIClient(
                    raise_request_exception=False
                )

                barrier.wait(timeout=15)

                if request["method"] == "DELETE":
                    response = client.delete(
                        request["url"]
                    )

                elif request["method"] == "PATCH":
                    response = client.patch(
                        request["url"],
                        request["payload"],
                        format="json",
                    )

                else:
                    raise ValueError(
                        "Unsupported request method"
                    )

                return {
                    "status": response.status_code,
                    "data": getattr(response, "data", None),
                    "request": request,
                }

            finally:
                connections.close_all()

        with ThreadPoolExecutor(
            max_workers=len(requests)
        ) as executor:

            futures = [
                executor.submit(worker, request)
                for request in requests
            ]

            return [
                future.result(timeout=30)
                for future in futures
            ]

    def assert_statuses(self, results, expected):
        self.assertCountEqual(
            [
                result["status"]
                for result in results
            ],
            expected,
            results,
        )

    def assert_database_changes(
        self,
        original,
        deleted_ids,
        changes=None,
    ):
        changes = changes or {}

        original["managers"] = [
            item
            for item in original["managers"]
            if item["id"] not in deleted_ids
        ]

        for item in original["managers"]:
            if item["id"] in changes:
                item.update(
                    changes[item["id"]]
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.assertFalse(
            Manager.objects.filter(
                pk__in=deleted_ids
            ).exists()
        )

    def assert_update_and_delete_statuses(
        self,
        results,
        allowed_update_statuses,
    ):
        deletion = next(
            result
            for result in results
            if result["request"]["method"] == "DELETE"
        )

        update = next(
            result
            for result in results
            if result["request"]["method"] == "PATCH"
        )

        self.assertEqual(
            deletion["status"],
            204,
            results,
        )

        self.assertIn(
            update["status"],
            allowed_update_statuses,
            results,
        )

    def test_concurrent_deletion_different_managers(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_request(
                    "DELETE",
                    self.manager.pk,
                ),
                self.build_request(
                    "DELETE",
                    self.other_manager.pk,
                ),
            ]
        )

        self.assert_statuses(
            results,
            [204, 204],
        )

        self.assert_database_changes(
            original,
            [
                self.manager.pk,
                self.other_manager.pk,
            ],
        )

    def test_concurrent_deletion_same_manager(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_request(
                    "DELETE",
                    self.manager.pk,
                )
                for _ in range(2)
            ]
        )

        self.assert_statuses(
            results,
            [204, 404],
        )

        self.assert_database_changes(
            original,
            [self.manager.pk],
        )

    def test_three_concurrent_deletions_same_manager(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_request(
                    "DELETE",
                    self.manager.pk,
                )
                for _ in range(3)
            ]
        )

        self.assert_statuses(
            results,
            [204, 404, 404],
        )

        self.assert_database_changes(
            original,
            [self.manager.pk],
        )

    def test_concurrent_valid_and_nonexistent_deletion(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_request(
                    "DELETE",
                    self.manager.pk,
                ),
                self.build_request(
                    "DELETE",
                    999999,
                ),
            ]
        )

        self.assert_statuses(
            results,
            [204, 404],
        )

        self.assert_database_changes(
            original,
            [self.manager.pk],
        )

    def test_concurrent_update_and_delete_different_managers(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_request(
                    "PATCH",
                    self.manager.pk,
                    {"nationality": "German"},
                ),
                self.build_request(
                    "DELETE",
                    self.other_manager.pk,
                ),
            ]
        )

        self.assert_statuses(
            results,
            [200, 204],
        )

        self.assert_database_changes(
            original,
            [self.other_manager.pk],
            {
                self.manager.pk: {
                    "nationality": "German",
                },
            },
        )

    def test_concurrent_update_and_delete_same_manager(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_request(
                    "PATCH",
                    self.manager.pk,
                    {"nationality": "German"},
                ),
                self.build_request(
                    "DELETE",
                    self.manager.pk,
                ),
            ]
        )

        self.assert_update_and_delete_statuses(
            results,
            [200, 404],
        )

        self.assert_database_changes(
            original,
            [self.manager.pk],
        )

    def test_concurrent_reassignment_and_deletion(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_request(
                    "PATCH",
                    self.manager.pk,
                    {"club": self.other_club.pk},
                ),
                self.build_request(
                    "DELETE",
                    self.manager.pk,
                ),
            ]
        )

        self.assert_update_and_delete_statuses(
            results,
            [200, 404],
        )

        self.assert_database_changes(
            original,
            [self.manager.pk],
        )

        self.assertFalse(
            Manager.objects.filter(
                club_id__in=[
                    self.club.pk,
                    self.other_club.pk,
                ]
            ).exists()
        )

    def test_concurrent_invalid_update_and_deletion(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests(
            [
                self.build_request(
                    "PATCH",
                    self.manager.pk,
                    {"first_name": ""},
                ),
                self.build_request(
                    "DELETE",
                    self.manager.pk,
                ),
            ]
        )

        self.assert_update_and_delete_statuses(
            results,
            [400, 404],
        )

        self.assert_database_changes(
            original,
            [self.manager.pk],
        )


class ManagerDestinationRaceTests(TransactionTestCase):

    def setUp(self):
        ManagerLeagueFilteringTests.setUp(self)

    def manager_snapshot(self):
        return ManagerCRUDTests.manager_snapshot(self)

    def database_snapshot(self):
        return ManagerClubValidationTests.database_snapshot(
            self
        )

    def execute_request(self, action):
        from rest_framework.test import APIClient

        client = APIClient(
            raise_request_exception=False
        )

        if action == "create":
            return client.post(
                self.list_url,
                self.payload,
                format="json",
            )

        return client.patch(
            self.detail_url,
            {
                "club": self.other_club.pk,
                "nationality": "German",
            },
            format="json",
        )

    def assert_destination_deleted_during_request(
        self,
        action,
    ):
        from unittest.mock import patch
        from managers.views import ManagerViewSet

        original = self.database_snapshot()

        method_name = f"perform_{action}"

        original_method = getattr(
            ManagerViewSet,
            method_name,
        )

        destination_id = self.other_club.pk

        def delete_destination(view, serializer):
            Club.objects.filter(
                pk=destination_id
            ).delete()

            return original_method(
                view,
                serializer,
            )

        with patch.object(
            ManagerViewSet,
            method_name,
            delete_destination,
        ):
            response = self.execute_request(action)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.assertEqual(
            response.status_code,
            400,
            getattr(response, "data", None),
        )

        self.assertIn("club", response.data)

    def assert_foreign_key_failure(self, action):
        from unittest.mock import patch
        from django.db import connection
        from managers.views import ManagerViewSet

        original = self.database_snapshot()

        method_name = f"perform_{action}"

        original_method = getattr(
            ManagerViewSet,
            method_name,
        )

        def invalid_destination(view, serializer):
            original_method(
                view,
                serializer,
            )

            Manager.objects.filter(
                pk=serializer.instance.pk
            ).update(
                club_id=999999
            )

            with connection.cursor() as cursor:
                cursor.execute(
                    "SET CONSTRAINTS ALL IMMEDIATE"
                )

        with patch.object(
            ManagerViewSet,
            method_name,
            invalid_destination,
        ):
            response = self.execute_request(action)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.assertEqual(
            response.status_code,
            400,
            getattr(response, "data", None),
        )

        self.assertIn("club", response.data)

    def assert_unknown_integrity_error(self, action):
        from unittest.mock import patch
        from django.db import IntegrityError
        from managers.views import ManagerViewSet

        original = self.database_snapshot()

        method_name = f"perform_{action}"

        original_method = getattr(
            ManagerViewSet,
            method_name,
        )

        def fail_after_save(view, serializer):
            original_method(
                view,
                serializer,
            )

            raise IntegrityError(
                "Simulated unrelated integrity error"
            )

        with patch.object(
            ManagerViewSet,
            method_name,
            fail_after_save,
        ):
            response = self.execute_request(action)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.assertEqual(
            response.status_code,
            500,
        )

    def test_destination_deleted_during_creation(self):
        self.assert_destination_deleted_during_request(
            "create"
        )

    def test_destination_deleted_during_update(self):
        self.assert_destination_deleted_during_request(
            "update"
        )

    def test_foreign_key_failure_during_creation(self):
        self.assert_foreign_key_failure(
            "create"
        )

    def test_foreign_key_failure_during_update(self):
        self.assert_foreign_key_failure(
            "update"
        )

    def test_unknown_integrity_error_during_creation(self):
        self.assert_unknown_integrity_error(
            "create"
        )

    def test_unknown_integrity_error_during_update(self):
        self.assert_unknown_integrity_error(
            "update"
        )
