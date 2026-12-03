from datetime import date

from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from config.test_helpers import (
    create_staff_user,
    staff_api_client,
)

from .models import Competition, Season


class SeasonAPITests(TestCase):

    def setUp(self):
        self.client = staff_api_client()

        self.competition = Competition.objects.create(
            name="Premier League",
            country="England",
            confederation="UEFA",
            competition_type="LEAGUE",
        )

        self.current_season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
            is_current=True,
        )

        self.previous_season = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 8, 1),
            end_date=date(2026, 5, 31),
            is_current=False,
        )

        self.list_url = reverse("season-list")

        self.detail_url = reverse(
            "season-detail",
            kwargs={"pk": self.current_season.id},
        )

    def test_get_seasons(self):
        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 2)

        self.assertCountEqual(
            [item["id"] for item in response.data],
            [
                self.current_season.id,
                self.previous_season.id,
            ],
        )

    def test_get_season_by_id(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["competition"],
            self.competition.id,
        )
        self.assertEqual(response.data["name"], "2026/27")
        self.assertEqual(
            response.data["start_date"],
            "2026-08-01",
        )
        self.assertEqual(
            response.data["end_date"],
            "2027-05-31",
        )
        self.assertTrue(response.data["is_current"])

    def test_create_season(self):
        payload = {
            "competition": self.competition.id,
            "name": "2027/28",
            "start_date": "2027-08-01",
            "end_date": "2028-05-31",
            "is_current": False,
        }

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

        season = Season.objects.get(
            pk=response.data["id"],
        )

        self.assertEqual(
            season.competition,
            self.competition,
        )
        self.assertEqual(season.name, "2027/28")
        self.assertEqual(
            season.start_date,
            date(2027, 8, 1),
        )
        self.assertEqual(
            season.end_date,
            date(2028, 5, 31),
        )
        self.assertFalse(season.is_current)
        self.assertEqual(Season.objects.count(), 3)

    def test_put_season(self):
        payload = {
            "competition": self.competition.id,
            "name": "2026-2027",
            "start_date": "2026-08-15",
            "end_date": "2027-05-30",
            "is_current": True,
        }

        response = self.client.put(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.current_season.refresh_from_db()

        self.assertEqual(
            self.current_season.name,
            "2026-2027",
        )
        self.assertEqual(
            self.current_season.start_date,
            date(2026, 8, 15),
        )
        self.assertEqual(
            self.current_season.end_date,
            date(2027, 5, 30),
        )
        self.assertEqual(
            self.current_season.competition,
            self.competition,
        )
        self.assertTrue(self.current_season.is_current)

    def test_patch_season(self):
        response = self.client.patch(
            self.detail_url,
            {"is_current": False},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.current_season.refresh_from_db()

        self.assertFalse(self.current_season.is_current)
        self.assertEqual(
            self.current_season.name,
            "2026/27",
        )
        self.assertEqual(
            self.current_season.competition,
            self.competition,
        )
        self.assertEqual(
            self.current_season.start_date,
            date(2026, 8, 1),
        )
        self.assertEqual(
            self.current_season.end_date,
            date(2027, 5, 31),
        )

    def test_delete_season(self):
        season_id = self.current_season.id

        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Season.objects.filter(pk=season_id).exists()
        )

        self.assertTrue(
            Season.objects.filter(
                pk=self.previous_season.id,
            ).exists()
        )

        self.assertTrue(
            Competition.objects.filter(
                pk=self.competition.id,
            ).exists()
        )

        self.assertEqual(Season.objects.count(), 1)

    def test_get_nonexistent_season(self):
        url = reverse(
            "season-detail",
            kwargs={"pk": 999999},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )


class SeasonValidationAPITests(TestCase):

    def setUp(self):
        self.client = staff_api_client()

        self.competition = Competition.objects.create(
            name="Premier League",
            competition_type="LEAGUE",
        )

        self.other_competition = Competition.objects.create(
            name="La Liga",
            competition_type="LEAGUE",
        )

        self.current_season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
            is_current=True,
        )

        self.previous_season = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 8, 1),
            end_date=date(2026, 5, 31),
            is_current=False,
        )

        self.list_url = reverse("season-list")

        self.detail_url = reverse(
            "season-detail",
            kwargs={"pk": self.current_season.id},
        )

        self.payload = {
            "competition": self.competition.id,
            "name": "2027/28",
            "start_date": "2027-08-01",
            "end_date": "2028-05-31",
            "is_current": False,
        }

    def assert_invalid_payload(self, payload, field):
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
        self.assertEqual(Season.objects.count(), 2)

    def create_valid_season(self, payload):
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

        return Season.objects.get(
            pk=response.data["id"],
        )

    def test_missing_competition(self):
        payload = self.payload.copy()
        payload.pop("competition")

        self.assert_invalid_payload(
            payload,
            "competition",
        )

    def test_invalid_competition_id(self):
        payload = {
            **self.payload,
            "competition": 999999,
        }

        self.assert_invalid_payload(
            payload,
            "competition",
        )

    def test_missing_name(self):
        payload = self.payload.copy()
        payload.pop("name")

        self.assert_invalid_payload(payload, "name")

    def test_blank_name(self):
        payload = {
            **self.payload,
            "name": "",
        }

        self.assert_invalid_payload(payload, "name")

    def test_name_exceeds_max_length(self):
        payload = {
            **self.payload,
            "name": "A" * 21,
        }

        self.assert_invalid_payload(payload, "name")

    def test_missing_start_date(self):
        payload = self.payload.copy()
        payload.pop("start_date")

        self.assert_invalid_payload(
            payload,
            "start_date",
        )

    def test_missing_end_date(self):
        payload = self.payload.copy()
        payload.pop("end_date")

        self.assert_invalid_payload(
            payload,
            "end_date",
        )

    def test_invalid_start_date_format(self):
        payload = {
            **self.payload,
            "start_date": "invalid-date",
        }

        self.assert_invalid_payload(
            payload,
            "start_date",
        )

    def test_invalid_end_date_format(self):
        payload = {
            **self.payload,
            "end_date": "invalid-date",
        }

        self.assert_invalid_payload(
            payload,
            "end_date",
        )

    def test_invalid_is_current_value(self):
        payload = {
            **self.payload,
            "is_current": "invalid-boolean",
        }

        self.assert_invalid_payload(
            payload,
            "is_current",
        )

    def test_duplicate_season_same_competition(self):
        payload = {
            **self.payload,
            "name": "2026/27",
        }

        self.assert_invalid_payload(
            payload,
            "non_field_errors",
        )

    def test_same_season_name_different_competition(self):
        payload = {
            **self.payload,
            "competition": self.other_competition.id,
            "name": "2026/27",
            "start_date": "2026-08-01",
            "end_date": "2027-05-31",
        }

        season = self.create_valid_season(payload)

        self.assertEqual(
            season.competition,
            self.other_competition,
        )

        self.assertEqual(season.name, "2026/27")

        self.assertEqual(
            Season.objects.filter(name="2026/27").count(),
            2,
        )

    def test_is_current_defaults_to_false(self):
        payload = self.payload.copy()
        payload.pop("is_current")

        season = self.create_valid_season(payload)

        self.assertFalse(season.is_current)

    def test_patch_duplicate_season_name(self):
        response = self.client.patch(
            self.detail_url,
            {"name": "2025/26"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn(
            "non_field_errors",
            response.data,
        )

        self.current_season.refresh_from_db()

        self.assertEqual(
            self.current_season.name,
            "2026/27",
        )

    def test_patch_invalid_competition_id(self):
        response = self.client.patch(
            self.detail_url,
            {"competition": 999999},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn(
            "competition",
            response.data,
        )

        self.current_season.refresh_from_db()

        self.assertEqual(
            self.current_season.competition,
            self.competition,
        )


class SeasonDateValidationAPITests(TestCase):

    def setUp(self):
        self.client = staff_api_client()

        self.competition = Competition.objects.create(
            name="Premier League",
            competition_type="LEAGUE",
        )

        self.season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
            is_current=True,
        )

        self.list_url = reverse("season-list")

        self.detail_url = reverse(
            "season-detail",
            kwargs={"pk": self.season.id},
        )

        self.payload = {
            "competition": self.competition.id,
            "name": "2027/28",
            "start_date": "2027-08-01",
            "end_date": "2028-05-31",
            "is_current": False,
        }

    def assert_original_dates(self):
        self.season.refresh_from_db()

        self.assertEqual(
            self.season.start_date,
            date(2026, 8, 1),
        )

        self.assertEqual(
            self.season.end_date,
            date(2027, 5, 31),
        )

    def test_create_valid_date_range(self):
        response = self.client.post(
            self.list_url,
            self.payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        season = Season.objects.get(
            pk=response.data["id"],
        )

        self.assertEqual(
            season.start_date,
            date(2027, 8, 1),
        )

        self.assertEqual(
            season.end_date,
            date(2028, 5, 31),
        )

    def test_create_same_start_and_end_date(self):
        payload = {
            **self.payload,
            "start_date": "2027-08-01",
            "end_date": "2027-08-01",
        }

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

        season = Season.objects.get(
            pk=response.data["id"],
        )

        self.assertEqual(
            season.start_date,
            season.end_date,
        )

    def test_reject_create_reversed_dates(self):
        payload = {
            **self.payload,
            "start_date": "2028-08-01",
            "end_date": "2027-05-31",
        }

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

        self.assertIn("end_date", response.data)
        self.assertEqual(Season.objects.count(), 1)

    def test_reject_put_reversed_dates(self):
        payload = {
            "competition": self.competition.id,
            "name": "2026/27",
            "start_date": "2027-08-01",
            "end_date": "2026-05-31",
            "is_current": True,
        }

        response = self.client.put(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("end_date", response.data)
        self.assert_original_dates()

    def test_reject_patch_start_date_after_end_date(self):
        response = self.client.patch(
            self.detail_url,
            {"start_date": "2027-06-01"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("end_date", response.data)
        self.assert_original_dates()

    def test_reject_patch_end_date_before_start_date(self):
        response = self.client.patch(
            self.detail_url,
            {"end_date": "2026-07-31"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("end_date", response.data)
        self.assert_original_dates()

    def test_patch_both_dates_with_valid_range(self):
        response = self.client.patch(
            self.detail_url,
            {
                "start_date": "2026-09-01",
                "end_date": "2027-06-30",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.season.refresh_from_db()

        self.assertEqual(
            self.season.start_date,
            date(2026, 9, 1),
        )

        self.assertEqual(
            self.season.end_date,
            date(2027, 6, 30),
        )

    def test_patch_unrelated_field(self):
        response = self.client.patch(
            self.detail_url,
            {"name": "2026-2027"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assert_original_dates()

        self.assertEqual(
            self.season.name,
            "2026-2027",
        )


class SeasonCurrentValidationAPITests(TestCase):

    def setUp(self):
        self.client = staff_api_client()

        self.competition = Competition.objects.create(
            name="Premier League",
            competition_type="LEAGUE",
        )

        self.other_competition = Competition.objects.create(
            name="La Liga",
            competition_type="LEAGUE",
        )

        self.current_season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
            is_current=True,
        )

        self.next_season = Season.objects.create(
            competition=self.competition,
            name="2027/28",
            start_date=date(2027, 8, 1),
            end_date=date(2028, 5, 31),
            is_current=False,
        )

        self.list_url = reverse("season-list")

        self.current_url = reverse(
            "season-detail",
            kwargs={"pk": self.current_season.id},
        )

        self.next_url = reverse(
            "season-detail",
            kwargs={"pk": self.next_season.id},
        )

        self.payload = {
            "competition": self.competition.id,
            "name": "2028/29",
            "start_date": "2028-08-01",
            "end_date": "2029-05-31",
            "is_current": True,
        }

    def assert_single_current_season(self):
        current_seasons = Season.objects.filter(
            competition=self.competition,
            is_current=True,
        )

        self.assertEqual(current_seasons.count(), 1)
        self.assertEqual(
            current_seasons.get().id,
            self.current_season.id,
        )

    def test_create_first_current_season(self):
        self.current_season.is_current = False
        self.current_season.save(
            update_fields=["is_current"],
        )

        response = self.client.post(
            self.list_url,
            self.payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        season = Season.objects.get(
            pk=response.data["id"],
        )

        self.assertTrue(season.is_current)

        self.assertEqual(
            Season.objects.filter(
                competition=self.competition,
                is_current=True,
            ).count(),
            1,
        )

    def test_reject_second_current_season(self):
        response = self.client.post(
            self.list_url,
            self.payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("is_current", response.data)
        self.assertEqual(Season.objects.count(), 2)
        self.assert_single_current_season()

    def test_create_non_current_season(self):
        payload = {
            **self.payload,
            "is_current": False,
        }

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

        season = Season.objects.get(
            pk=response.data["id"],
        )

        self.assertFalse(season.is_current)
        self.assert_single_current_season()

    def test_create_current_season_other_competition(self):
        payload = {
            **self.payload,
            "competition": self.other_competition.id,
        }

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

        season = Season.objects.get(
            pk=response.data["id"],
        )

        self.assertTrue(season.is_current)

        self.assertEqual(
            season.competition,
            self.other_competition,
        )

        self.assert_single_current_season()

    def test_reject_patch_second_current_season(self):
        response = self.client.patch(
            self.next_url,
            {"is_current": True},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("is_current", response.data)

        self.next_season.refresh_from_db()

        self.assertFalse(self.next_season.is_current)
        self.assert_single_current_season()

    def test_deactivate_current_season(self):
        response = self.client.patch(
            self.current_url,
            {"is_current": False},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.current_season.refresh_from_db()

        self.assertFalse(self.current_season.is_current)

        self.assertFalse(
            Season.objects.filter(
                competition=self.competition,
                is_current=True,
            ).exists()
        )

    def test_activate_after_deactivation(self):
        response = self.client.patch(
            self.current_url,
            {"is_current": False},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        response = self.client.patch(
            self.next_url,
            {"is_current": True},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.current_season.refresh_from_db()
        self.next_season.refresh_from_db()

        self.assertFalse(self.current_season.is_current)
        self.assertTrue(self.next_season.is_current)

        self.assertEqual(
            Season.objects.filter(
                competition=self.competition,
                is_current=True,
            ).count(),
            1,
        )

    def test_update_unrelated_field_current_season(self):
        response = self.client.patch(
            self.current_url,
            {"name": "2026-2027"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.current_season.refresh_from_db()

        self.assertEqual(
            self.current_season.name,
            "2026-2027",
        )

        self.assertTrue(self.current_season.is_current)
        self.assert_single_current_season()

    def test_reject_move_current_season_to_occupied_competition(self):
        other_season = Season.objects.create(
            competition=self.other_competition,
            name="2025/26",
            start_date=date(2025, 8, 1),
            end_date=date(2026, 5, 31),
            is_current=True,
        )

        response = self.client.patch(
            self.current_url,
            {"competition": self.other_competition.id},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("is_current", response.data)

        self.current_season.refresh_from_db()
        other_season.refresh_from_db()

        self.assertEqual(
            self.current_season.competition,
            self.competition,
        )

        self.assertTrue(other_season.is_current)
        self.assert_single_current_season()

    def test_reject_put_second_current_season(self):
        payload = {
            "competition": self.competition.id,
            "name": "2027/28",
            "start_date": "2027-08-01",
            "end_date": "2028-05-31",
            "is_current": True,
        }

        response = self.client.put(
            self.next_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("is_current", response.data)

        self.next_season.refresh_from_db()

        self.assertFalse(self.next_season.is_current)
        self.assert_single_current_season()


class SeasonCurrentConstraintTests(TestCase):

    def setUp(self):
        self.competition = Competition.objects.create(
            name="Premier League",
            competition_type="LEAGUE",
        )

        self.other_competition = Competition.objects.create(
            name="La Liga",
            competition_type="LEAGUE",
        )

    def create_season(
        self,
        competition,
        name,
        year,
        is_current=False,
    ):
        return Season.objects.create(
            competition=competition,
            name=name,
            start_date=date(year, 8, 1),
            end_date=date(year + 1, 5, 31),
            is_current=is_current,
        )

    def assert_current_constraint_violation(self, operation):
        from django.db import IntegrityError, transaction

        with self.assertRaises(IntegrityError) as context:
            with transaction.atomic():
                operation()

        self.assertEqual(
            context.exception.__cause__.diag.constraint_name,
            "unique_current_season_per_competition",
        )

    def test_create_first_current_season(self):
        season = self.create_season(
            self.competition,
            "2026/27",
            2026,
            is_current=True,
        )

        self.assertTrue(season.is_current)

        self.assertEqual(
            Season.objects.filter(
                competition=self.competition,
                is_current=True,
            ).count(),
            1,
        )

    def test_reject_second_current_season(self):
        first = self.create_season(
            self.competition,
            "2026/27",
            2026,
            is_current=True,
        )

        self.assert_current_constraint_violation(
            lambda: self.create_season(
                self.competition,
                "2027/28",
                2027,
                is_current=True,
            )
        )

        self.assertEqual(Season.objects.count(), 1)

        first.refresh_from_db()
        self.assertTrue(first.is_current)

    def test_allow_multiple_non_current_seasons(self):
        self.create_season(
            self.competition,
            "2026/27",
            2026,
            is_current=True,
        )

        self.create_season(
            self.competition,
            "2025/26",
            2025,
        )

        self.create_season(
            self.competition,
            "2027/28",
            2027,
        )

        self.assertEqual(
            Season.objects.filter(
                competition=self.competition,
                is_current=False,
            ).count(),
            2,
        )

        self.assertEqual(Season.objects.count(), 3)

    def test_allow_current_seasons_different_competitions(self):
        first = self.create_season(
            self.competition,
            "2026/27",
            2026,
            is_current=True,
        )

        second = self.create_season(
            self.other_competition,
            "2026/27",
            2026,
            is_current=True,
        )

        self.assertTrue(first.is_current)
        self.assertTrue(second.is_current)

        self.assertEqual(
            Season.objects.filter(
                is_current=True,
            ).count(),
            2,
        )

    def test_reject_activating_second_current_season(self):
        first = self.create_season(
            self.competition,
            "2026/27",
            2026,
            is_current=True,
        )

        second = self.create_season(
            self.competition,
            "2027/28",
            2027,
        )

        self.assert_current_constraint_violation(
            lambda: Season.objects.filter(
                pk=second.pk,
            ).update(is_current=True)
        )

        first.refresh_from_db()
        second.refresh_from_db()

        self.assertTrue(first.is_current)
        self.assertFalse(second.is_current)

    def test_activate_after_deactivation(self):
        first = self.create_season(
            self.competition,
            "2026/27",
            2026,
            is_current=True,
        )

        second = self.create_season(
            self.competition,
            "2027/28",
            2027,
        )

        first.is_current = False
        first.save(update_fields=["is_current"])

        second.is_current = True
        second.save(update_fields=["is_current"])

        first.refresh_from_db()
        second.refresh_from_db()

        self.assertFalse(first.is_current)
        self.assertTrue(second.is_current)

        self.assertEqual(
            Season.objects.filter(
                competition=self.competition,
                is_current=True,
            ).count(),
            1,
        )

    def test_reject_move_to_occupied_competition(self):
        first = self.create_season(
            self.competition,
            "2026/27",
            2026,
            is_current=True,
        )

        second = self.create_season(
            self.other_competition,
            "2025/26",
            2025,
            is_current=True,
        )

        self.assert_current_constraint_violation(
            lambda: Season.objects.filter(
                pk=first.pk,
            ).update(
                competition=self.other_competition,
            )
        )

        first.refresh_from_db()
        second.refresh_from_db()

        self.assertEqual(
            first.competition,
            self.competition,
        )

        self.assertEqual(
            second.competition,
            self.other_competition,
        )

        self.assertTrue(first.is_current)
        self.assertTrue(second.is_current)


class SeasonIntegrityErrorAPITests(TestCase):

    def setUp(self):
        self.competition = Competition.objects.create(
            name="Premier League",
            competition_type="LEAGUE",
        )

        self.current_season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
            is_current=True,
        )

        self.next_season = Season.objects.create(
            competition=self.competition,
            name="2027/28",
            start_date=date(2027, 8, 1),
            end_date=date(2028, 5, 31),
            is_current=False,
        )

        self.client = staff_api_client()
        self.list_url = reverse("season-list")

        self.detail_url = reverse(
            "season-detail",
            args=[self.next_season.pk],
        )

        self.payload = {
            "competition": self.competition.pk,
            "name": "2028/29",
            "start_date": "2028-08-01",
            "end_date": "2029-05-31",
            "is_current": True,
        }

    def assert_original_seasons_unchanged(self):
        self.current_season.refresh_from_db()
        self.next_season.refresh_from_db()

        self.assertTrue(self.current_season.is_current)
        self.assertFalse(self.next_season.is_current)
        self.assertEqual(Season.objects.count(), 2)

    def test_current_season_conflict_during_create(self):
        from unittest.mock import patch

        with patch(
            "competitions.serializers.SeasonSerializer.validate",
            autospec=True,
            side_effect=lambda serializer, attrs: attrs,
        ):
            response = self.client.post(
                self.list_url,
                self.payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("is_current", response.data)
        self.assert_original_seasons_unchanged()

    def test_current_season_conflict_during_patch(self):
        from unittest.mock import patch

        with patch(
            "competitions.serializers.SeasonSerializer.validate",
            autospec=True,
            side_effect=lambda serializer, attrs: attrs,
        ):
            response = self.client.patch(
                self.detail_url,
                {"is_current": True},
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("is_current", response.data)
        self.assert_original_seasons_unchanged()

    def test_current_season_conflict_during_put(self):
        from unittest.mock import patch

        payload = {
            "competition": self.competition.pk,
            "name": "2027/28",
            "start_date": "2027-08-01",
            "end_date": "2028-05-31",
            "is_current": True,
        }

        with patch(
            "competitions.serializers.SeasonSerializer.validate",
            autospec=True,
            side_effect=lambda serializer, attrs: attrs,
        ):
            response = self.client.put(
                self.detail_url,
                payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn("is_current", response.data)
        self.assert_original_seasons_unchanged()

    def test_duplicate_season_name_database_conflict(self):
        from unittest.mock import patch

        payload = {
            **self.payload,
            "name": self.current_season.name,
            "is_current": False,
        }

        with patch(
            "competitions.serializers.SeasonSerializer.get_validators",
            return_value=[],
        ):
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

        self.assertIn("non_field_errors", response.data)

        self.assertIn(
            "A season with this name already exists",
            str(response.data["non_field_errors"]),
        )

        self.assert_original_seasons_unchanged()

    def test_unknown_integrity_error_is_reraised(self):
        from django.db import IntegrityError
        from competitions.views import SeasonViewSet

        view = SeasonViewSet()
        error = IntegrityError("Unexpected database error")

        with self.assertRaises(IntegrityError) as context:
            view._handle_integrity_error(error)

        self.assertIs(context.exception, error)


class SeasonConcurrencyAPITests(TransactionTestCase):

    def setUp(self):
        self.staff_user = create_staff_user()

        self.competition = Competition.objects.create(
            name="Premier League",
            competition_type="LEAGUE",
        )

        self.first_season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
            is_current=False,
        )

        self.second_season = Season.objects.create(
            competition=self.competition,
            name="2027/28",
            start_date=date(2027, 8, 1),
            end_date=date(2028, 5, 31),
            is_current=False,
        )

    def run_concurrent_requests(self, requests):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections, connections
        from unittest.mock import patch
        from competitions.serializers import SeasonSerializer

        barrier = Barrier(2)
        original_validate = SeasonSerializer.validate

        def synchronized_validate(serializer, attrs):
            validated = original_validate(serializer, attrs)
            barrier.wait(timeout=10)
            return validated

        def execute_request(request):
            close_old_connections()

            try:
                method, url, payload = request
                client = staff_api_client(user=self.staff_user)

                response = getattr(client, method)(
                    url,
                    payload,
                    format="json",
                )

                return response.status_code, response.data

            finally:
                connections.close_all()

        with patch.object(
            SeasonSerializer,
            "validate",
            synchronized_validate,
        ):
            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = [
                    executor.submit(execute_request, request)
                    for request in requests
                ]

                return [
                    future.result(timeout=30)
                    for future in futures
                ]

    def assert_concurrent_results(
        self,
        results,
        success_status,
    ):
        self.assertCountEqual(
            [code for code, data in results],
            [
                success_status,
                status.HTTP_400_BAD_REQUEST,
            ],
        )

        for code, data in results:
            if code == status.HTTP_400_BAD_REQUEST:
                self.assertIn("is_current", data)

        self.assertEqual(
            Season.objects.filter(
                competition=self.competition,
                is_current=True,
            ).count(),
            1,
        )

    def test_concurrent_current_season_creation(self):
        url = reverse("season-list")

        first_payload = {
            "competition": self.competition.pk,
            "name": "2028/29",
            "start_date": "2028-08-01",
            "end_date": "2029-05-31",
            "is_current": True,
        }

        second_payload = {
            "competition": self.competition.pk,
            "name": "2029/30",
            "start_date": "2029-08-01",
            "end_date": "2030-05-31",
            "is_current": True,
        }

        results = self.run_concurrent_requests([
            ("post", url, first_payload),
            ("post", url, second_payload),
        ])

        self.assert_concurrent_results(
            results,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(Season.objects.count(), 3)

    def test_concurrent_patch_activation(self):
        first_url = reverse(
            "season-detail",
            args=[self.first_season.pk],
        )

        second_url = reverse(
            "season-detail",
            args=[self.second_season.pk],
        )

        results = self.run_concurrent_requests([
            ("patch", first_url, {"is_current": True}),
            ("patch", second_url, {"is_current": True}),
        ])

        self.assert_concurrent_results(
            results,
            status.HTTP_200_OK,
        )

        self.assertEqual(Season.objects.count(), 2)

    def test_concurrent_put_activation(self):
        first_url = reverse(
            "season-detail",
            args=[self.first_season.pk],
        )

        second_url = reverse(
            "season-detail",
            args=[self.second_season.pk],
        )

        first_payload = {
            "competition": self.competition.pk,
            "name": "2026/27",
            "start_date": "2026-08-01",
            "end_date": "2027-05-31",
            "is_current": True,
        }

        second_payload = {
            "competition": self.competition.pk,
            "name": "2027/28",
            "start_date": "2027-08-01",
            "end_date": "2028-05-31",
            "is_current": True,
        }

        results = self.run_concurrent_requests([
            ("put", first_url, first_payload),
            ("put", second_url, second_payload),
        ])

        self.assert_concurrent_results(
            results,
            status.HTTP_200_OK,
        )

        self.assertEqual(Season.objects.count(), 2)


class SeasonDateConstraintTests(TestCase):

    def setUp(self):
        self.competition = Competition.objects.create(
            name="Premier League",
            competition_type="LEAGUE",
        )

        self.season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
            is_current=True,
        )

    def create_season(self, start_date, end_date):
        return Season.objects.create(
            competition=self.competition,
            name="2027/28",
            start_date=start_date,
            end_date=end_date,
            is_current=False,
        )

    def assert_date_constraint_violation(self, operation):
        from django.db import IntegrityError, transaction

        with self.assertRaises(IntegrityError) as context:
            with transaction.atomic():
                operation()

        self.assertEqual(
            context.exception.__cause__.diag.constraint_name,
            "valid_season_date_range",
        )

    def assert_original_dates_unchanged(self):
        self.season.refresh_from_db()

        self.assertEqual(
            self.season.start_date,
            date(2026, 8, 1),
        )

        self.assertEqual(
            self.season.end_date,
            date(2027, 5, 31),
        )

    def test_database_allows_valid_date_range(self):
        season = self.create_season(
            date(2027, 8, 1),
            date(2028, 5, 31),
        )

        season.refresh_from_db()

        self.assertEqual(
            season.start_date,
            date(2027, 8, 1),
        )

        self.assertEqual(
            season.end_date,
            date(2028, 5, 31),
        )

    def test_database_allows_identical_dates(self):
        season = self.create_season(
            date(2027, 8, 1),
            date(2027, 8, 1),
        )

        season.refresh_from_db()

        self.assertEqual(
            season.start_date,
            season.end_date,
        )

    def test_database_rejects_reversed_dates(self):
        self.assert_date_constraint_violation(
            lambda: self.create_season(
                date(2027, 8, 1),
                date(2027, 7, 31),
            )
        )

        self.assertEqual(Season.objects.count(), 1)

    def test_database_rejects_invalid_start_date_update(self):
        self.assert_date_constraint_violation(
            lambda: Season.objects.filter(
                pk=self.season.pk,
            ).update(
                start_date=date(2027, 6, 1),
            )
        )

        self.assert_original_dates_unchanged()

    def test_database_rejects_invalid_end_date_update(self):
        self.assert_date_constraint_violation(
            lambda: Season.objects.filter(
                pk=self.season.pk,
            ).update(
                end_date=date(2026, 7, 31),
            )
        )

        self.assert_original_dates_unchanged()

    def test_database_allows_valid_date_range_update(self):
        Season.objects.filter(
            pk=self.season.pk,
        ).update(
            start_date=date(2026, 9, 1),
            end_date=date(2027, 6, 30),
        )

        self.season.refresh_from_db()

        self.assertEqual(
            self.season.start_date,
            date(2026, 9, 1),
        )

        self.assertEqual(
            self.season.end_date,
            date(2027, 6, 30),
        )

    def test_database_rejects_invalid_date_range_update(self):
        self.assert_date_constraint_violation(
            lambda: Season.objects.filter(
                pk=self.season.pk,
            ).update(
                start_date=date(2027, 8, 1),
                end_date=date(2027, 7, 31),
            )
        )

        self.assert_original_dates_unchanged()


class SeasonDateIntegrityErrorAPITests(TestCase):

    def setUp(self):
        self.client = staff_api_client()

        self.competition = Competition.objects.create(
            name="Premier League",
            competition_type="LEAGUE",
        )

        self.season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
            is_current=True,
        )

        self.list_url = reverse("season-list")

        self.detail_url = reverse(
            "season-detail",
            args=[self.season.pk],
        )

    def assert_date_error(self, response):
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("end_date", response.data)

        self.assertEqual(
            str(response.data["end_date"]),
            "The end date cannot be earlier than the start date.",
        )

        self.season.refresh_from_db()

        self.assertEqual(
            self.season.start_date,
            date(2026, 8, 1),
        )

        self.assertEqual(
            self.season.end_date,
            date(2027, 5, 31),
        )

        self.assertEqual(self.season.name, "2026/27")
        self.assertTrue(self.season.is_current)
        self.assertEqual(Season.objects.count(), 1)

    def test_database_date_conflict_during_create(self):
        from unittest.mock import patch

        payload = {
            "competition": self.competition.pk,
            "name": "2027/28",
            "start_date": "2027-08-01",
            "end_date": "2027-07-31",
            "is_current": False,
        }

        with patch(
            "competitions.serializers.SeasonSerializer.validate",
            autospec=True,
            side_effect=lambda serializer, attrs: attrs,
        ):
            response = self.client.post(
                self.list_url,
                payload,
                format="json",
            )

        self.assert_date_error(response)

    def test_database_date_conflict_during_patch(self):
        from unittest.mock import patch

        with patch(
            "competitions.serializers.SeasonSerializer.validate",
            autospec=True,
            side_effect=lambda serializer, attrs: attrs,
        ):
            response = self.client.patch(
                self.detail_url,
                {"end_date": "2026-07-31"},
                format="json",
            )

        self.assert_date_error(response)

    def test_database_date_conflict_during_put(self):
        from unittest.mock import patch

        payload = {
            "competition": self.competition.pk,
            "name": "2026/27",
            "start_date": "2027-06-01",
            "end_date": "2027-05-31",
            "is_current": True,
        }

        with patch(
            "competitions.serializers.SeasonSerializer.validate",
            autospec=True,
            side_effect=lambda serializer, attrs: attrs,
        ):
            response = self.client.put(
                self.detail_url,
                payload,
                format="json",
            )

        self.assert_date_error(response)


class SeasonFilteringAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = reverse("season-list")

        self.premier_league = Competition.objects.create(
            name="Premier League",
            competition_type="LEAGUE",
        )

        self.la_liga = Competition.objects.create(
            name="La Liga",
            competition_type="LEAGUE",
        )

        self.champions_league = Competition.objects.create(
            name="UEFA Champions League",
            competition_type="CONTINENTAL_CUP",
        )

        self.epl_current = self.create_season(
            self.premier_league, 2026, True,
        )

        self.epl_previous = self.create_season(
            self.premier_league, 2025, False,
        )

        self.epl_upcoming = self.create_season(
            self.premier_league, 2027, False,
        )

        self.laliga_current = self.create_season(
            self.la_liga, 2026, True,
        )

        self.laliga_previous = self.create_season(
            self.la_liga, 2025, False,
        )

        self.ucl_current = self.create_season(
            self.champions_league, 2026, True,
        )

    def create_season(self, competition, year, is_current):
        return Season.objects.create(
            competition=competition,
            name=f"{year}/{str(year + 1)[-2:]}",
            start_date=date(year, 8, 1),
            end_date=date(year + 1, 5, 31),
            is_current=is_current,
        )

    def assert_filtered_seasons(self, params, expected):
        response = self.client.get(self.url, params)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertCountEqual(
            [item["id"] for item in response.data],
            [season.pk for season in expected],
        )

    def test_filter_by_competition(self):
        self.assert_filtered_seasons(
            {"competition": self.premier_league.pk},
            [
                self.epl_current,
                self.epl_previous,
                self.epl_upcoming,
            ],
        )

    def test_filter_current_seasons(self):
        self.assert_filtered_seasons(
            {"current": "true"},
            [
                self.epl_current,
                self.laliga_current,
                self.ucl_current,
            ],
        )

    def test_filter_non_current_seasons(self):
        self.assert_filtered_seasons(
            {"current": "false"},
            [
                self.epl_previous,
                self.epl_upcoming,
                self.laliga_previous,
            ],
        )

    def test_filter_current_using_one(self):
        self.assert_filtered_seasons(
            {"current": "1"},
            [
                self.epl_current,
                self.laliga_current,
                self.ucl_current,
            ],
        )

    def test_filter_non_current_using_zero(self):
        self.assert_filtered_seasons(
            {"current": "0"},
            [
                self.epl_previous,
                self.epl_upcoming,
                self.laliga_previous,
            ],
        )

    def test_filter_current_case_insensitive(self):
        self.assert_filtered_seasons(
            {"current": "TRUE"},
            [
                self.epl_current,
                self.laliga_current,
                self.ucl_current,
            ],
        )

    def test_filter_non_current_case_insensitive(self):
        self.assert_filtered_seasons(
            {"current": "FaLsE"},
            [
                self.epl_previous,
                self.epl_upcoming,
                self.laliga_previous,
            ],
        )

    def test_filter_competition_and_current(self):
        self.assert_filtered_seasons(
            {
                "competition": self.premier_league.pk,
                "current": "true",
            },
            [self.epl_current],
        )

    def test_filter_competition_and_non_current(self):
        self.assert_filtered_seasons(
            {
                "competition": self.premier_league.pk,
                "current": "false",
            },
            [
                self.epl_previous,
                self.epl_upcoming,
            ],
        )

    def test_filter_nonexistent_competition(self):
        self.assert_filtered_seasons(
            {"competition": 999999},
            [],
        )

    def test_empty_filter_values(self):
        self.assert_filtered_seasons(
            {"competition": "", "current": ""},
            list(Season.objects.all()),
        )

    def test_no_filters_returns_all_seasons(self):
        self.assert_filtered_seasons(
            {},
            list(Season.objects.all()),
        )


class SeasonFilterValidationAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.client.raise_request_exception = False

        self.url = reverse("season-list")

        self.competition = Competition.objects.create(
            name="Premier League",
            competition_type="LEAGUE",
        )

        self.season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
            is_current=True,
        )

    def assert_invalid_filter(self, params, field):
        response = self.client.get(self.url, params)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn(field, response.data)

    def test_reject_non_numeric_competition(self):
        self.assert_invalid_filter(
            {"competition": "abc"},
            "competition",
        )

    def test_reject_negative_competition_id(self):
        self.assert_invalid_filter(
            {"competition": "-1"},
            "competition",
        )

    def test_reject_zero_competition_id(self):
        self.assert_invalid_filter(
            {"competition": "0"},
            "competition",
        )

    def test_reject_decimal_competition_id(self):
        self.assert_invalid_filter(
            {"competition": "1.5"},
            "competition",
        )

    def test_reject_invalid_current_value(self):
        self.assert_invalid_filter(
            {"current": "maybe"},
            "current",
        )

    def test_reject_invalid_numeric_current_value(self):
        self.assert_invalid_filter(
            {"current": "2"},
            "current",
        )

    def test_reject_invalid_combined_filter(self):
        self.assert_invalid_filter(
            {
                "competition": self.competition.pk,
                "current": "invalid",
            },
            "current",
        )


class SeasonModelTests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.premier_league = Competition.objects.create(
            name="Premier League",
            competition_type="LEAGUE",
        )

        self.la_liga = Competition.objects.create(
            name="La Liga",
            competition_type="LEAGUE",
        )

        self.current = Season.objects.create(
            competition=self.premier_league,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
            is_current=True,
        )

        self.previous = Season.objects.create(
            competition=self.premier_league,
            name="2025/26",
            start_date=date(2025, 8, 1),
            end_date=date(2026, 5, 31),
        )

        self.upcoming = Season.objects.create(
            competition=self.premier_league,
            name="2027/28",
            start_date=date(2027, 8, 1),
            end_date=date(2028, 5, 31),
        )

    def test_season_string_representation(self):
        self.assertEqual(
            str(self.current),
            "Premier League - 2026/27",
        )

    def test_season_default_ordering(self):
        self.assertEqual(
            list(Season.objects.all()),
            [
                self.upcoming,
                self.current,
                self.previous,
            ],
        )

    def test_season_api_ordering(self):
        response = self.client.get(
            reverse("season-list"),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            [item["id"] for item in response.data],
            [
                self.upcoming.pk,
                self.current.pk,
                self.previous.pk,
            ],
        )

    def test_season_competition_relationship(self):
        self.assertEqual(
            self.current.competition,
            self.premier_league,
        )

        self.assertEqual(
            self.current.competition_id,
            self.premier_league.pk,
        )

    def test_competition_reverse_relationship(self):
        self.assertCountEqual(
            list(self.premier_league.seasons.all()),
            [
                self.current,
                self.previous,
                self.upcoming,
            ],
        )

        self.assertFalse(
            self.la_liga.seasons.exists(),
        )

    def test_model_is_current_defaults_to_false(self):
        self.previous.refresh_from_db()

        self.assertFalse(
            self.previous.is_current,
        )

    def test_database_rejects_duplicate_season_name(self):
        from django.db import IntegrityError, transaction

        with self.assertRaises(IntegrityError) as context:
            with transaction.atomic():
                Season.objects.create(
                    competition=self.premier_league,
                    name=self.current.name,
                    start_date=date(2026, 8, 1),
                    end_date=date(2027, 5, 31),
                    is_current=False,
                )

        self.assertEqual(
            context.exception.__cause__.diag.constraint_name,
            "unique_competition_season",
        )

        self.assertEqual(
            self.premier_league.seasons.count(),
            3,
        )


class SeasonRelationshipTests(TestCase):

    def setUp(self):
        from leagues.models import League
        from clubs.models import Club
        from competitions.models import (
            CompetitionEntry,
            CompetitionGroup,
            KnockoutRound,
        )
        from fixtures.models import Match
        from django.utils import timezone

        self.competition = Competition.objects.create(
            name="UEFA Champions League",
            competition_type="CONTINENTAL_CUP",
        )

        self.current = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
            is_current=True,
        )

        self.previous = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 8, 1),
            end_date=date(2026, 5, 31),
        )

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

        self.current_group = CompetitionGroup.objects.create(
            season=self.current,
            name="Group A",
        )

        self.previous_group = CompetitionGroup.objects.create(
            season=self.previous,
            name="Group A",
        )

        self.current_entry = CompetitionEntry.objects.create(
            season=self.current,
            club=self.liverpool,
            group=self.current_group,
        )

        self.previous_entry = CompetitionEntry.objects.create(
            season=self.previous,
            club=self.liverpool,
            group=self.previous_group,
        )

        CompetitionEntry.objects.create(
            season=self.current,
            club=self.arsenal,
            group=self.current_group,
        )

        CompetitionEntry.objects.create(
            season=self.previous,
            club=self.arsenal,
            group=self.previous_group,
        )

        self.current_round = KnockoutRound.objects.create(
            season=self.current,
            name="ROUND_OF_16",
            order=1,
        )

        self.previous_round = KnockoutRound.objects.create(
            season=self.previous,
            name="ROUND_OF_16",
            order=1,
        )

        self.current_match = Match.objects.create(
            season=self.current,
            home_club=self.liverpool,
            away_club=self.arsenal,
            kickoff=timezone.now(),
        )

        self.previous_match = Match.objects.create(
            season=self.previous,
            home_club=self.liverpool,
            away_club=self.arsenal,
            kickoff=timezone.now() - timezone.timedelta(days=365),
        )

    def test_competition_entry_season_relationship(self):
        self.assertEqual(
            self.current_entry.season,
            self.current,
        )

        self.assertEqual(
            self.current_entry.season_id,
            self.current.pk,
        )

    def test_season_entries_reverse_relationship(self):
        self.assertEqual(
            self.current.entries.count(),
            2,
        )

        self.assertIn(
            self.current_entry,
            self.current.entries.all(),
        )

        self.assertNotIn(
            self.previous_entry,
            self.current.entries.all(),
        )

    def test_competition_group_season_relationship(self):
        self.assertEqual(
            self.current_group.season,
            self.current,
        )

        self.assertEqual(
            self.current_group.season_id,
            self.current.pk,
        )

    def test_season_groups_reverse_relationship(self):
        self.assertEqual(
            list(self.current.groups.all()),
            [self.current_group],
        )

        self.assertNotIn(
            self.previous_group,
            self.current.groups.all(),
        )

    def test_knockout_round_season_relationship(self):
        self.assertEqual(
            self.current_round.season,
            self.current,
        )

        self.assertEqual(
            self.current_round.season_id,
            self.current.pk,
        )

    def test_season_knockout_rounds_reverse_relationship(self):
        self.assertEqual(
            list(self.current.knockout_rounds.all()),
            [self.current_round],
        )

        self.assertNotIn(
            self.previous_round,
            self.current.knockout_rounds.all(),
        )

    def test_fixture_season_relationship(self):
        self.assertEqual(
            self.current_match.season,
            self.current,
        )

        self.assertEqual(
            self.current_match.season_id,
            self.current.pk,
        )

    def test_season_matches_reverse_relationship(self):
        self.assertEqual(
            list(self.current.matches.all()),
            [self.current_match],
        )

        self.assertNotIn(
            self.previous_match,
            self.current.matches.all(),
        )


class SeasonDeletionAPITests(TestCase):

    def setUp(self):
        SeasonDeletionTests.setUp(self)

        self.client = staff_api_client()
        self.client.raise_request_exception = False

        self.season_url = reverse(
            "season-detail",
            args=[self.season.pk],
        )

        self.competition_url = reverse(
            "competition-detail",
            args=[self.competition.pk],
        )

    def create_fixture(self):
        return SeasonDeletionTests.create_fixture(self)

    def create_occupied_group(self):
        group = self.CompetitionGroup.objects.create(
            season=self.season,
            name="Group A",
        )

        entry = self.CompetitionEntry.objects.create(
            season=self.season,
            club=self.liverpool,
            group=group,
        )

        return group, entry

    def assert_season_preserved(self):
        self.assertTrue(
            Season.objects.filter(
                pk=self.season.pk,
            ).exists(),
        )

    def assert_competition_preserved(self):
        self.assertTrue(
            Competition.objects.filter(
                pk=self.competition.pk,
            ).exists(),
        )

        self.assertEqual(
            Season.objects.filter(
                competition=self.competition,
            ).count(),
            2,
        )

    def test_delete_empty_season(self):
        response = self.client.delete(self.season_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Season.objects.filter(
                pk=self.season.pk,
            ).exists(),
        )

    def test_delete_season_with_ungrouped_entries(self):
        entry = self.CompetitionEntry.objects.create(
            season=self.season,
            club=self.liverpool,
        )

        response = self.client.delete(self.season_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            self.CompetitionEntry.objects.filter(
                pk=entry.pk,
            ).exists(),
        )

        self.assertFalse(
            Season.objects.filter(
                pk=self.season.pk,
            ).exists(),
        )

    def test_delete_season_with_empty_groups(self):
        group = self.CompetitionGroup.objects.create(
            season=self.season,
            name="Group A",
        )

        response = self.client.delete(self.season_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            self.CompetitionGroup.objects.filter(
                pk=group.pk,
            ).exists(),
        )

        self.assertFalse(
            Season.objects.filter(
                pk=self.season.pk,
            ).exists(),
        )

    def test_reject_season_deletion_with_fixtures(self):
        fixture = self.create_fixture()

        response = self.client.delete(self.season_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("season", response.data)

        self.assert_season_preserved()

        self.assertTrue(
            self.Match.objects.filter(
                pk=fixture.pk,
            ).exists(),
        )

    def test_reject_season_deletion_with_occupied_groups(self):
        group, entry = self.create_occupied_group()

        response = self.client.delete(self.season_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("season", response.data)

        self.assert_season_preserved()

        self.assertTrue(
            self.CompetitionGroup.objects.filter(
                pk=group.pk,
            ).exists(),
        )

        self.assertTrue(
            self.CompetitionEntry.objects.filter(
                pk=entry.pk,
            ).exists(),
        )

    def test_delete_competition_with_empty_seasons(self):
        response = self.client.delete(
            self.competition_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Competition.objects.filter(
                pk=self.competition.pk,
            ).exists(),
        )

        self.assertFalse(
            Season.objects.filter(
                competition_id=self.competition.pk,
            ).exists(),
        )

    def test_reject_competition_deletion_with_fixtures(self):
        fixture = self.create_fixture()

        response = self.client.delete(
            self.competition_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("competition", response.data)

        self.assert_competition_preserved()

        self.assertTrue(
            self.Match.objects.filter(
                pk=fixture.pk,
            ).exists(),
        )

    def test_reject_competition_deletion_with_occupied_groups(self):
        group, entry = self.create_occupied_group()

        response = self.client.delete(
            self.competition_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("competition", response.data)

        self.assert_competition_preserved()

        self.assertTrue(
            self.CompetitionGroup.objects.filter(
                pk=group.pk,
            ).exists(),
        )

        self.assertTrue(
            self.CompetitionEntry.objects.filter(
                pk=entry.pk,
            ).exists(),
        )


class SeasonDeletionTests(TestCase):

    def setUp(self):
        from competitions.models import (
            CompetitionEntry,
            CompetitionGroup,
            KnockoutRound,
            KnockoutTie,
        )
        from fixtures.models import Match
        from clubs.models import Club
        from leagues.models import League

        self.CompetitionEntry = CompetitionEntry
        self.CompetitionGroup = CompetitionGroup
        self.KnockoutRound = KnockoutRound
        self.KnockoutTie = KnockoutTie
        self.Match = Match

        self.competition = Competition.objects.create(
            name="UEFA Champions League",
            competition_type="CONTINENTAL_CUP",
        )

        self.season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 5, 31),
            is_current=True,
        )

        self.previous = Season.objects.create(
            competition=self.competition,
            name="2025/26",
            start_date=date(2025, 8, 1),
            end_date=date(2026, 5, 31),
        )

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

    def create_fixture(self):
        from django.utils import timezone

        return self.Match.objects.create(
            season=self.season,
            home_club=self.liverpool,
            away_club=self.arsenal,
            kickoff=timezone.now(),
        )

    def test_delete_empty_season(self):
        season_id = self.season.pk

        self.season.delete()

        self.assertFalse(
            Season.objects.filter(pk=season_id).exists(),
        )

        self.assertTrue(
            Season.objects.filter(
                pk=self.previous.pk,
            ).exists(),
        )

        self.assertTrue(
            Competition.objects.filter(
                pk=self.competition.pk,
            ).exists(),
        )

    def test_competition_cascade_deletes_empty_seasons(self):
        competition_id = self.competition.pk

        self.competition.delete()

        self.assertFalse(
            Competition.objects.filter(
                pk=competition_id,
            ).exists(),
        )

        self.assertFalse(
            Season.objects.filter(
                competition_id=competition_id,
            ).exists(),
        )

    def test_season_cascade_deletes_ungrouped_entries(self):
        entry = self.CompetitionEntry.objects.create(
            season=self.season,
            club=self.liverpool,
        )

        entry_id = entry.pk

        self.season.delete()

        self.assertFalse(
            self.CompetitionEntry.objects.filter(
                pk=entry_id,
            ).exists(),
        )

        self.assertTrue(
            type(self.liverpool).objects.filter(
                pk=self.liverpool.pk,
            ).exists(),
        )

    def test_season_cascade_deletes_empty_groups(self):
        group = self.CompetitionGroup.objects.create(
            season=self.season,
            name="Group A",
        )

        group_id = group.pk

        self.season.delete()

        self.assertFalse(
            self.CompetitionGroup.objects.filter(
                pk=group_id,
            ).exists(),
        )

    def test_season_cascade_deletes_knockout_rounds_and_ties(self):
        knockout_round = self.KnockoutRound.objects.create(
            season=self.season,
            name="ROUND_OF_16",
            order=1,
        )

        tie = self.KnockoutTie.objects.create(
            knockout_round=knockout_round,
            home_club=self.liverpool,
            away_club=self.arsenal,
        )

        round_id = knockout_round.pk
        tie_id = tie.pk

        self.season.delete()

        self.assertFalse(
            self.KnockoutRound.objects.filter(
                pk=round_id,
            ).exists(),
        )

        self.assertFalse(
            self.KnockoutTie.objects.filter(
                pk=tie_id,
            ).exists(),
        )

    def test_reject_season_deletion_with_fixtures(self):
        from django.db.models.deletion import ProtectedError

        fixture = self.create_fixture()

        with self.assertRaises(ProtectedError):
            self.season.delete()

        self.assertTrue(
            Season.objects.filter(
                pk=self.season.pk,
            ).exists(),
        )

        self.assertTrue(
            self.Match.objects.filter(
                pk=fixture.pk,
                season_id=self.season.pk,
            ).exists(),
        )

    def test_reject_season_deletion_with_occupied_groups(self):
        from django.db.models.deletion import ProtectedError

        group = self.CompetitionGroup.objects.create(
            season=self.season,
            name="Group A",
        )

        entry = self.CompetitionEntry.objects.create(
            season=self.season,
            club=self.liverpool,
            group=group,
        )

        with self.assertRaises(ProtectedError):
            self.season.delete()

        self.assertTrue(
            Season.objects.filter(
                pk=self.season.pk,
            ).exists(),
        )

        self.assertTrue(
            self.CompetitionGroup.objects.filter(
                pk=group.pk,
            ).exists(),
        )

        self.assertTrue(
            self.CompetitionEntry.objects.filter(
                pk=entry.pk,
                group_id=group.pk,
            ).exists(),
        )

    def test_reject_competition_deletion_with_protected_season(self):
        from django.db.models.deletion import ProtectedError

        fixture = self.create_fixture()

        with self.assertRaises(ProtectedError):
            self.competition.delete()

        self.assertTrue(
            Competition.objects.filter(
                pk=self.competition.pk,
            ).exists(),
        )

        self.assertEqual(
            Season.objects.filter(
                competition=self.competition,
            ).count(),
            2,
        )

        self.assertTrue(
            self.Match.objects.filter(
                pk=fixture.pk,
            ).exists(),
        )
