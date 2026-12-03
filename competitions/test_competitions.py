from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from config.test_helpers import staff_api_client

from .models import Competition


class CompetitionAPITests(TestCase):

    def setUp(self):
        self.client = staff_api_client()

        self.premier_league = Competition.objects.create(
            name="Premier League",
            country="England",
            confederation="UEFA",
            competition_type="LEAGUE",
            founded=1992,
        )

        self.champions_league = Competition.objects.create(
            name="UEFA Champions League",
            confederation="UEFA",
            competition_type="CONTINENTAL_CUP",
            founded=1955,
        )

        self.list_url = reverse("competition-list")

        self.detail_url = reverse(
            "competition-detail",
            kwargs={"pk": self.premier_league.id},
        )

    def test_get_competitions(self):
        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(len(response.data), 2)

    def test_get_competition_by_id(self):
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
        self.assertEqual(response.data["confederation"], "UEFA")
        self.assertEqual(
            response.data["competition_type"],
            "LEAGUE",
        )
        self.assertEqual(response.data["founded"], 1992)

    def test_create_competition(self):
        payload = {
            "name": "FA Cup",
            "country": "England",
            "confederation": "UEFA",
            "competition_type": "DOMESTIC_CUP",
            "founded": 1871,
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

        competition = Competition.objects.get(
            pk=response.data["id"],
        )

        self.assertEqual(competition.name, "FA Cup")
        self.assertEqual(competition.country, "England")
        self.assertEqual(competition.confederation, "UEFA")
        self.assertEqual(
            competition.competition_type,
            "DOMESTIC_CUP",
        )
        self.assertEqual(competition.founded, 1871)
        self.assertEqual(Competition.objects.count(), 3)

    def test_put_competition(self):
        payload = {
            "name": "English Premier League",
            "country": "England",
            "confederation": "UEFA",
            "competition_type": "LEAGUE",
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
        self.assertEqual(
            self.premier_league.competition_type,
            "LEAGUE",
        )

    def test_patch_competition(self):
        response = self.client.patch(
            self.detail_url,
            {"name": "English Premier League"},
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
        self.assertEqual(
            self.premier_league.confederation,
            "UEFA",
        )
        self.assertEqual(
            self.premier_league.competition_type,
            "LEAGUE",
        )
        self.assertEqual(
            self.premier_league.founded,
            1992,
        )

    def test_delete_competition(self):
        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Competition.objects.filter(
                pk=self.premier_league.id,
            ).exists()
        )

        self.assertTrue(
            Competition.objects.filter(
                pk=self.champions_league.id,
            ).exists()
        )

        self.assertEqual(Competition.objects.count(), 1)

    def test_get_nonexistent_competition(self):
        url = reverse(
            "competition-detail",
            kwargs={"pk": 999999},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )


class CompetitionValidationAPITests(TestCase):

    def setUp(self):
        self.client = staff_api_client()

        self.competition = Competition.objects.create(
            name="Premier League",
            country="England",
            confederation="UEFA",
            competition_type="LEAGUE",
            founded=1992,
        )

        self.list_url = reverse("competition-list")

        self.detail_url = reverse(
            "competition-detail",
            kwargs={"pk": self.competition.id},
        )

        self.payload = {
            "name": "FA Cup",
            "country": "England",
            "confederation": "UEFA",
            "competition_type": "DOMESTIC_CUP",
            "founded": 1871,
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
        self.assertEqual(Competition.objects.count(), 1)

    def create_valid_competition(self, payload):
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

        return Competition.objects.get(
            pk=response.data["id"],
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

    def test_missing_competition_type(self):
        payload = self.payload.copy()
        payload.pop("competition_type")

        self.assert_invalid_payload(
            payload,
            "competition_type",
        )

    def test_invalid_competition_type(self):
        payload = {
            **self.payload,
            "competition_type": "INVALID_TYPE",
        }

        self.assert_invalid_payload(
            payload,
            "competition_type",
        )

    def test_name_exceeds_max_length(self):
        payload = {
            **self.payload,
            "name": "A" * 151,
        }

        self.assert_invalid_payload(payload, "name")

    def test_country_exceeds_max_length(self):
        payload = {
            **self.payload,
            "country": "A" * 101,
        }

        self.assert_invalid_payload(payload, "country")

    def test_confederation_exceeds_max_length(self):
        payload = {
            **self.payload,
            "confederation": "A" * 21,
        }

        self.assert_invalid_payload(
            payload,
            "confederation",
        )

    def test_negative_founded_year(self):
        payload = {
            **self.payload,
            "founded": -1,
        }

        self.assert_invalid_payload(payload, "founded")

    def test_missing_country(self):
        payload = self.payload.copy()
        payload.pop("country")

        competition = self.create_valid_competition(
            payload,
        )

        self.assertIsNone(competition.country)

    def test_null_country(self):
        payload = {
            **self.payload,
            "country": None,
        }

        competition = self.create_valid_competition(
            payload,
        )

        self.assertIsNone(competition.country)

    def test_missing_confederation(self):
        payload = self.payload.copy()
        payload.pop("confederation")

        competition = self.create_valid_competition(
            payload,
        )

        self.assertEqual(competition.confederation, "")

    def test_missing_founded_year(self):
        payload = self.payload.copy()
        payload.pop("founded")

        competition = self.create_valid_competition(
            payload,
        )

        self.assertIsNone(competition.founded)

    def test_all_supported_competition_types(self):
        competition_types = [
            ("Premier Division", "LEAGUE"),
            ("FA Cup", "DOMESTIC_CUP"),
            ("Champions League", "CONTINENTAL_CUP"),
            ("FIFA World Cup", "INTERNATIONAL"),
            ("Friendly Tournament", "OTHER"),
        ]

        for name, competition_type in competition_types:
            with self.subTest(
                competition_type=competition_type,
            ):
                payload = {
                    "name": name,
                    "competition_type": competition_type,
                }

                competition = (
                    self.create_valid_competition(payload)
                )

                self.assertEqual(
                    competition.competition_type,
                    competition_type,
                )

        self.assertEqual(Competition.objects.count(), 6)

    def test_patch_invalid_competition_type(self):
        response = self.client.patch(
            self.detail_url,
            {"competition_type": "INVALID_TYPE"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn(
            "competition_type",
            response.data,
        )

        self.competition.refresh_from_db()

        self.assertEqual(
            self.competition.competition_type,
            "LEAGUE",
        )


class CompetitionFilteringAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.list_url = reverse("competition-list")

        self.premier_league = Competition.objects.create(
            name="Premier League",
            country="England",
            confederation="UEFA",
            competition_type="LEAGUE",
        )

        self.la_liga = Competition.objects.create(
            name="La Liga",
            country="Spain",
            confederation="UEFA",
            competition_type="LEAGUE",
        )

        self.fa_cup = Competition.objects.create(
            name="FA Cup",
            country="England",
            confederation="UEFA",
            competition_type="DOMESTIC_CUP",
        )

        self.champions_league = Competition.objects.create(
            name="UEFA Champions League",
            confederation="UEFA",
            competition_type="CONTINENTAL_CUP",
        )

        self.caf_champions_league = Competition.objects.create(
            name="CAF Champions League",
            confederation="CAF",
            competition_type="CONTINENTAL_CUP",
        )

        self.psl = Competition.objects.create(
            name="Premier Soccer League",
            country="South Africa",
            confederation="CAF",
            competition_type="LEAGUE",
        )

        self.world_cup = Competition.objects.create(
            name="FIFA World Cup",
            competition_type="INTERNATIONAL",
        )

    def assert_filter_results(self, params, expected):
        response = self.client.get(
            self.list_url,
            params,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertCountEqual(
            [item["id"] for item in response.data],
            [competition.id for competition in expected],
        )

    def test_filter_by_competition_type(self):
        self.assert_filter_results(
            {"type": "LEAGUE"},
            [
                self.premier_league,
                self.la_liga,
                self.psl,
            ],
        )

    def test_filter_by_lowercase_competition_type(self):
        self.assert_filter_results(
            {"type": "continental_cup"},
            [
                self.champions_league,
                self.caf_champions_league,
            ],
        )

    def test_filter_by_country(self):
        self.assert_filter_results(
            {"country": "England"},
            [
                self.premier_league,
                self.fa_cup,
            ],
        )

    def test_filter_by_country_case_insensitive(self):
        self.assert_filter_results(
            {"country": "eNgLaNd"},
            [
                self.premier_league,
                self.fa_cup,
            ],
        )

    def test_filter_by_confederation(self):
        self.assert_filter_results(
            {"confederation": "UEFA"},
            [
                self.premier_league,
                self.la_liga,
                self.fa_cup,
                self.champions_league,
            ],
        )

    def test_filter_by_confederation_case_insensitive(self):
        self.assert_filter_results(
            {"confederation": "caf"},
            [
                self.caf_champions_league,
                self.psl,
            ],
        )

    def test_filter_by_type_and_country(self):
        self.assert_filter_results(
            {
                "type": "LEAGUE",
                "country": "England",
            },
            [self.premier_league],
        )

    def test_filter_by_all_three_fields(self):
        self.assert_filter_results(
            {
                "type": "league",
                "country": "south africa",
                "confederation": "caf",
            },
            [self.psl],
        )

    def test_filter_unknown_competition_type(self):
        self.assert_filter_results(
            {"type": "INVALID_TYPE"},
            [],
        )

    def test_filter_unknown_country(self):
        self.assert_filter_results(
            {"country": "Unknown Country"},
            [],
        )

    def test_filter_unknown_confederation(self):
        self.assert_filter_results(
            {"confederation": "UNKNOWN"},
            [],
        )

    def test_conflicting_filters(self):
        self.assert_filter_results(
            {
                "type": "LEAGUE",
                "country": "England",
                "confederation": "CAF",
            },
            [],
        )

    def test_empty_filter_values(self):
        self.assert_filter_results(
            {
                "type": "",
                "country": "",
                "confederation": "",
            },
            [
                self.premier_league,
                self.la_liga,
                self.fa_cup,
                self.champions_league,
                self.caf_champions_league,
                self.psl,
                self.world_cup,
            ],
        )


class CompetitionModelTests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.premier_league = Competition.objects.create(
            name="Premier League",
            country="England",
            confederation="UEFA",
            competition_type="LEAGUE",
            founded=1992,
        )

        self.champions_league = Competition.objects.create(
            name="UEFA Champions League",
            confederation="UEFA",
            competition_type="CONTINENTAL_CUP",
            founded=1955,
        )

        self.fa_cup = Competition.objects.create(
            name="FA Cup",
            country="England",
            confederation="UEFA",
            competition_type="DOMESTIC_CUP",
            founded=1871,
        )

        self.expected_order = [
            "FA Cup",
            "Premier League",
            "UEFA Champions League",
        ]

    def test_competition_string_representation(self):
        self.assertEqual(
            str(self.premier_league),
            "Premier League",
        )

    def test_competition_default_ordering(self):
        names = list(
            Competition.objects.values_list(
                "name",
                flat=True,
            )
        )

        self.assertEqual(names, self.expected_order)

    def test_competition_api_ordering(self):
        response = self.client.get(
            reverse("competition-list"),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        names = [
            item["name"]
            for item in response.data
        ]

        self.assertEqual(names, self.expected_order)

    def test_country_defaults_to_none(self):
        competition = Competition.objects.create(
            name="FIFA World Cup",
            competition_type="INTERNATIONAL",
        )

        competition.refresh_from_db()

        self.assertIsNone(competition.country)

    def test_confederation_defaults_to_empty_string(self):
        competition = Competition.objects.create(
            name="FIFA World Cup",
            competition_type="INTERNATIONAL",
        )

        competition.refresh_from_db()

        self.assertEqual(competition.confederation, "")

    def test_founded_year_defaults_to_none(self):
        competition = Competition.objects.create(
            name="Friendly Tournament",
            competition_type="OTHER",
        )

        competition.refresh_from_db()

        self.assertIsNone(competition.founded)

    def test_supported_competition_type_definitions(self):
        expected_types = {
            "LEAGUE": "Domestic League",
            "DOMESTIC_CUP": "Domestic Cup",
            "CONTINENTAL_CUP": "Continental Cup",
            "INTERNATIONAL": "International",
            "OTHER": "Other",
        }

        self.assertEqual(
            dict(Competition.CompetitionType.choices),
            expected_types,
        )
