from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from config.test_helpers import staff_api_client

from leagues.models import League
from .models import Club


class ClubAPITests(TestCase):

    def setUp(self):
        self.client = staff_api_client()

        self.premier_league = League.objects.create(
            name="Premier League",
            country="England",
            code="EPL",
            founded=1992,
        )

        self.liverpool = Club.objects.create(
            name="Liverpool",
            short_name="LIV",
            league=self.premier_league,
            city="Liverpool",
            founded=1892,
            stadium_name="Anfield",
        )

        self.arsenal = Club.objects.create(
            name="Arsenal",
            short_name="ARS",
            league=self.premier_league,
            city="London",
            founded=1886,
            stadium_name="Emirates Stadium",
        )

        self.list_url = reverse("club-list")

        self.detail_url = reverse(
            "club-detail",
            kwargs={"pk": self.liverpool.id},
        )

    def test_get_clubs(self):
        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(len(response.data), 2)

    def test_get_club_by_id(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(response.data["name"], "Liverpool")
        self.assertEqual(response.data["short_name"], "LIV")
        self.assertEqual(
            response.data["league"],
            self.premier_league.id,
        )
        self.assertEqual(response.data["city"], "Liverpool")
        self.assertEqual(response.data["founded"], 1892)
        self.assertEqual(
            response.data["stadium_name"],
            "Anfield",
        )

    def test_create_club(self):
        payload = {
            "name": "Chelsea",
            "short_name": "CHE",
            "league": self.premier_league.id,
            "city": "London",
            "founded": 1905,
            "stadium_name": "Stamford Bridge",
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

        club = Club.objects.get(pk=response.data["id"])

        self.assertEqual(club.name, "Chelsea")
        self.assertEqual(club.short_name, "CHE")
        self.assertEqual(club.league, self.premier_league)
        self.assertEqual(club.city, "London")
        self.assertEqual(club.founded, 1905)
        self.assertEqual(
            club.stadium_name,
            "Stamford Bridge",
        )
        self.assertEqual(Club.objects.count(), 3)

    def test_put_club(self):
        payload = {
            "name": "Liverpool FC",
            "short_name": "LFC",
            "league": self.premier_league.id,
            "city": "Liverpool",
            "founded": 1892,
            "stadium_name": "Anfield",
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

        self.liverpool.refresh_from_db()

        self.assertEqual(self.liverpool.name, "Liverpool FC")
        self.assertEqual(self.liverpool.short_name, "LFC")
        self.assertEqual(
            self.liverpool.league,
            self.premier_league,
        )

    def test_patch_club(self):
        response = self.client.patch(
            self.detail_url,
            {"name": "Liverpool FC"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.liverpool.refresh_from_db()

        self.assertEqual(self.liverpool.name, "Liverpool FC")
        self.assertEqual(self.liverpool.short_name, "LIV")
        self.assertEqual(self.liverpool.city, "Liverpool")
        self.assertEqual(self.liverpool.founded, 1892)
        self.assertEqual(self.liverpool.stadium_name, "Anfield")
        self.assertEqual(
            self.liverpool.league,
            self.premier_league,
        )

    def test_delete_club(self):
        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Club.objects.filter(
                pk=self.liverpool.id,
            ).exists()
        )
        self.assertEqual(Club.objects.count(), 1)

        self.assertTrue(
            League.objects.filter(
                pk=self.premier_league.id,
            ).exists()
        )

    def test_get_nonexistent_club(self):
        url = reverse(
            "club-detail",
            kwargs={"pk": 999999},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )


class ClubValidationAPITests(TestCase):

    def setUp(self):
        self.client = staff_api_client()
        self.list_url = reverse("club-list")

        self.premier_league = League.objects.create(
            name="Premier League",
            country="England",
            code="EPL",
            founded=1992,
        )

        self.liverpool = Club.objects.create(
            name="Liverpool",
            short_name="LIV",
            league=self.premier_league,
            city="Liverpool",
            founded=1892,
            stadium_name="Anfield",
        )

        self.payload = {
            "name": "Chelsea",
            "short_name": "CHE",
            "league": self.premier_league.id,
            "city": "London",
            "founded": 1905,
            "stadium_name": "Stamford Bridge",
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
        self.assertEqual(Club.objects.count(), 1)

    def test_reject_missing_name(self):
        self.payload.pop("name")
        self.assert_invalid_payload(self.payload, "name")

    def test_reject_missing_short_name(self):
        self.payload.pop("short_name")
        self.assert_invalid_payload(
            self.payload,
            "short_name",
        )

    def test_reject_missing_league(self):
        self.payload.pop("league")
        self.assert_invalid_payload(self.payload, "league")

    def test_reject_missing_city(self):
        self.payload.pop("city")
        self.assert_invalid_payload(self.payload, "city")

    def test_reject_missing_stadium_name(self):
        self.payload.pop("stadium_name")
        self.assert_invalid_payload(
            self.payload,
            "stadium_name",
        )

    def test_reject_blank_name(self):
        self.payload["name"] = ""
        self.assert_invalid_payload(self.payload, "name")

    def test_reject_invalid_league(self):
        self.payload["league"] = 999999
        self.assert_invalid_payload(self.payload, "league")

    def test_reject_name_exceeding_max_length(self):
        self.payload["name"] = "A" * 121
        self.assert_invalid_payload(self.payload, "name")

    def test_reject_short_name_exceeding_max_length(self):
        self.payload["short_name"] = "A" * 51
        self.assert_invalid_payload(
            self.payload,
            "short_name",
        )

    def test_reject_city_exceeding_max_length(self):
        self.payload["city"] = "A" * 101
        self.assert_invalid_payload(self.payload, "city")

    def test_reject_stadium_name_exceeding_max_length(self):
        self.payload["stadium_name"] = "A" * 121
        self.assert_invalid_payload(
            self.payload,
            "stadium_name",
        )

    def test_reject_negative_founded_year(self):
        self.payload["founded"] = -1900
        self.assert_invalid_payload(
            self.payload,
            "founded",
        )

    def test_allow_club_without_founded_year(self):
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

        club = Club.objects.get(pk=response.data["id"])

        self.assertIsNone(club.founded)
        self.assertEqual(club.league, self.premier_league)
        self.assertEqual(Club.objects.count(), 2)

    def test_reject_update_with_invalid_league(self):
        url = reverse(
            "club-detail",
            kwargs={"pk": self.liverpool.id},
        )

        response = self.client.patch(
            url,
            {"league": 999999},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn("league", response.data)

        self.liverpool.refresh_from_db()

        self.assertEqual(
            self.liverpool.league,
            self.premier_league,
        )


class ClubModelTests(TestCase):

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

        self.liverpool = Club.objects.create(
            name="Liverpool",
            short_name="LIV",
            league=self.premier_league,
            city="Liverpool",
            founded=1892,
            stadium_name="Anfield",
        )

        self.arsenal = Club.objects.create(
            name="Arsenal",
            short_name="ARS",
            league=self.premier_league,
            city="London",
            founded=1886,
            stadium_name="Emirates Stadium",
        )

        self.barcelona = Club.objects.create(
            name="Barcelona",
            short_name="BAR",
            league=self.la_liga,
            city="Barcelona",
            founded=1899,
            stadium_name="Camp Nou",
        )

    def test_club_string_representation(self):
        self.assertEqual(
            str(self.liverpool),
            "Liverpool",
        )

    def test_club_default_ordering(self):
        names = list(
            Club.objects.values_list(
                "name",
                flat=True,
            )
        )

        self.assertEqual(
            names,
            ["Arsenal", "Barcelona", "Liverpool"],
        )

    def test_club_api_ordering(self):
        client = APIClient()

        response = client.get(
            reverse("club-list")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        names = [
            club["name"]
            for club in response.data
        ]

        self.assertEqual(
            names,
            ["Arsenal", "Barcelona", "Liverpool"],
        )

    def test_founded_year_defaults_to_none(self):
        club = Club.objects.create(
            name="Chelsea",
            short_name="CHE",
            league=self.premier_league,
            city="London",
            stadium_name="Stamford Bridge",
        )

        club.refresh_from_db()

        self.assertIsNone(club.founded)

    def test_club_league_relationship(self):
        self.assertEqual(
            self.liverpool.league,
            self.premier_league,
        )

        self.assertEqual(
            self.barcelona.league,
            self.la_liga,
        )

    def test_league_reverse_relationship(self):
        clubs = list(
            self.premier_league.clubs.values_list(
                "name",
                flat=True,
            )
        )

        self.assertEqual(
            clubs,
            ["Arsenal", "Liverpool"],
        )

    def test_league_cascade_deletion(self):
        self.premier_league.delete()

        self.assertFalse(
            Club.objects.filter(
                pk=self.liverpool.id,
            ).exists()
        )

        self.assertFalse(
            Club.objects.filter(
                pk=self.arsenal.id,
            ).exists()
        )

        self.assertTrue(
            Club.objects.filter(
                pk=self.barcelona.id,
            ).exists()
        )

        self.assertTrue(
            League.objects.filter(
                pk=self.la_liga.id,
            ).exists()
        )

        self.assertEqual(Club.objects.count(), 1)

    def test_club_league_reassignment(self):
        client = staff_api_client()

        url = reverse(
            "club-detail",
            kwargs={"pk": self.liverpool.id},
        )

        response = client.patch(
            url,
            {"league": self.la_liga.id},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.liverpool.refresh_from_db()

        self.assertEqual(
            self.liverpool.league,
            self.la_liga,
        )

        self.assertFalse(
            self.premier_league.clubs.filter(
                pk=self.liverpool.id,
            ).exists()
        )

        self.assertTrue(
            self.la_liga.clubs.filter(
                pk=self.liverpool.id,
            ).exists()
        )
