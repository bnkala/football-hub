from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from config.test_helpers import staff_api_client

from .models import League


class LeagueAPITests(TestCase):

    def setUp(self):
        self.client = staff_api_client()

        self.premier_league = League.objects.create(
            name="Premier League",
            country="England",
            code="EPL",
            founded=1992,
        )

        self.la_liga = League.objects.create(
            name="La Liga",
            country="Spain",
            code="LALIGA",
            founded=1929,
        )

        self.list_url = reverse("league-list")

        self.detail_url = reverse(
            "league-detail",
            kwargs={"pk": self.premier_league.id},
        )

    def test_get_leagues(self):
        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(len(response.data), 2)

    def test_get_league_by_id(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            response.data["name"],
            "Premier League",
        )
        self.assertEqual(response.data["country"], "England")
        self.assertEqual(response.data["code"], "EPL")
        self.assertEqual(response.data["founded"], 1992)

    def test_create_league(self):
        payload = {
            "name": "Bundesliga",
            "country": "Germany",
            "code": "BUNDESLIGA",
            "founded": 1963,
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

        league = League.objects.get(code="BUNDESLIGA")

        self.assertEqual(league.name, "Bundesliga")
        self.assertEqual(league.country, "Germany")
        self.assertEqual(league.founded, 1963)
        self.assertEqual(League.objects.count(), 3)

    def test_put_league(self):
        payload = {
            "name": "English Premier League",
            "country": "England",
            "code": "EPL",
            "founded": 1992,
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

        self.premier_league.refresh_from_db()

        self.assertEqual(
            self.premier_league.name,
            "English Premier League",
        )

    def test_patch_league(self):
        payload = {
            "name": "English Premier League",
        }

        response = self.client.patch(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.premier_league.refresh_from_db()

        self.assertEqual(
            self.premier_league.name,
            "English Premier League",
        )
        self.assertEqual(
            self.premier_league.country,
            "England",
        )
        self.assertEqual(self.premier_league.code, "EPL")
        self.assertEqual(self.premier_league.founded, 1992)

    def test_delete_league(self):
        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            League.objects.filter(
                pk=self.premier_league.id,
            ).exists()
        )
        self.assertEqual(League.objects.count(), 1)

    def test_get_nonexistent_league(self):
        url = reverse(
            "league-detail",
            kwargs={"pk": 999999},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )


class LeagueValidationAPITests(TestCase):

    def setUp(self):
        self.client = staff_api_client()
        self.list_url = reverse("league-list")

        self.premier_league = League.objects.create(
            name="Premier League",
            country="England",
            code="EPL",
            founded=1992,
        )

        self.la_liga = League.objects.create(
            name="La Liga",
            country="Spain",
            code="LALIGA",
            founded=1929,
        )

        self.payload = {
            "name": "Serie A",
            "country": "Italy",
            "code": "SERIEA",
            "founded": 1898,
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
        )
        self.assertIn(field, response.data)
        self.assertEqual(League.objects.count(), 2)

    def test_reject_duplicate_league_code(self):
        self.payload["code"] = "EPL"

        self.assert_invalid_payload(
            self.payload,
            "code",
        )

    def test_reject_missing_name(self):
        self.payload.pop("name")

        self.assert_invalid_payload(
            self.payload,
            "name",
        )

    def test_reject_missing_country(self):
        self.payload.pop("country")

        self.assert_invalid_payload(
            self.payload,
            "country",
        )

    def test_reject_missing_code(self):
        self.payload.pop("code")

        self.assert_invalid_payload(
            self.payload,
            "code",
        )

    def test_reject_blank_name(self):
        self.payload["name"] = ""

        self.assert_invalid_payload(
            self.payload,
            "name",
        )

    def test_reject_name_exceeding_max_length(self):
        self.payload["name"] = "A" * 101

        self.assert_invalid_payload(
            self.payload,
            "name",
        )

    def test_reject_code_exceeding_max_length(self):
        self.payload["code"] = "A" * 11

        self.assert_invalid_payload(
            self.payload,
            "code",
        )

    def test_reject_negative_founded_year(self):
        self.payload["founded"] = -1900

        self.assert_invalid_payload(
            self.payload,
            "founded",
        )

    def test_allow_league_without_founded_year(self):
        self.payload.pop("founded")

        response = self.client.post(
            self.list_url,
            self.payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        league = League.objects.get(code="SERIEA")

        self.assertIsNone(league.founded)
        self.assertEqual(League.objects.count(), 3)

    def test_reject_update_with_duplicate_code(self):
        url = reverse(
            "league-detail",
            kwargs={"pk": self.premier_league.id},
        )

        response = self.client.patch(
            url,
            {"code": "LALIGA"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn("code", response.data)

        self.premier_league.refresh_from_db()

        self.assertEqual(
            self.premier_league.code,
            "EPL",
        )


from django.db import IntegrityError, transaction


class LeagueModelTests(TestCase):

    def setUp(self):
        self.premier_league = League.objects.create(
            name="Premier League",
            country="England",
            code="EPL",
            founded=1992,
        )

        self.la_liga = League.objects.create(
            name="La Liga",
            country="Spain",
            code="LALIGA",
            founded=1929,
        )

        self.bundesliga = League.objects.create(
            name="Bundesliga",
            country="Germany",
            code="BUNDESLIGA",
            founded=1963,
        )

    def test_league_string_representation(self):
        self.assertEqual(
            str(self.premier_league),
            "Premier League",
        )

    def test_league_default_ordering(self):
        names = list(
            League.objects.values_list(
                "name",
                flat=True,
            )
        )

        self.assertEqual(
            names,
            [
                "Bundesliga",
                "La Liga",
                "Premier League",
            ],
        )

    def test_league_api_ordering(self):
        client = APIClient()

        response = client.get(
            reverse("league-list")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        names = [
            league["name"]
            for league in response.data
        ]

        self.assertEqual(
            names,
            [
                "Bundesliga",
                "La Liga",
                "Premier League",
            ],
        )

    def test_database_rejects_duplicate_code(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                League.objects.create(
                    name="Duplicate League",
                    country="England",
                    code="EPL",
                )

        self.assertEqual(League.objects.count(), 3)

    def test_founded_year_defaults_to_none(self):
        league = League.objects.create(
            name="Serie A",
            country="Italy",
            code="SERIEA",
        )

        league.refresh_from_db()

        self.assertIsNone(league.founded)
