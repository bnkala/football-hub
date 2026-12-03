
from django.test import TestCase, TransactionTestCase
from rest_framework import status

from config.test_helpers import (
    create_staff_user,
    staff_api_client,
)

from leagues.models import League
from clubs.models import Club
from stadiums.models import Stadium


class StadiumAPITests(TestCase):

    def setUp(self):
        self.staff_user = create_staff_user()
        self.client = staff_api_client(user=self.staff_user)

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

        self.stadium = Stadium.objects.create(
            name="Anfield",
            city="Liverpool",
            capacity=61276,
            opened=1884,
            club=self.club,
        )

        self.url = "/api/stadiums/"
        self.detail_url = f"{self.url}{self.stadium.id}/"

    def test_get_stadiums(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_get_stadium_by_id(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Anfield")

    def test_create_stadium(self):
        second_club = Club.objects.create(
            name="Arsenal",
            short_name="ARS",
            league=self.league,
            city="London",
            founded=1886,
            stadium_name="Emirates Stadium",
        )

        payload = {
            "name": "Emirates Stadium",
            "city": "London",
            "capacity": 60704,
            "opened": 2006,
            "club": second_club.id,
        }

        response = self.client.post(
            self.url, payload, format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertEqual(Stadium.objects.count(), 2)

    def test_put_stadium(self):
        payload = {
            "name": "Anfield",
            "city": "Liverpool",
            "capacity": 62000,
            "opened": 1884,
            "club": self.club.id,
        }

        response = self.client.put(
            self.detail_url, payload, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.stadium.refresh_from_db()
        self.assertEqual(self.stadium.capacity, 62000)

    def test_patch_stadium(self):
        response = self.client.patch(
            self.detail_url,
            {"capacity": 63000},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.stadium.refresh_from_db()
        self.assertEqual(self.stadium.capacity, 63000)

    def test_delete_stadium(self):
        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(
            Stadium.objects.filter(id=self.stadium.id).exists()
        )

    def test_invalid_stadium(self):
        response = self.client.post(
            self.url,
            {
                "name": "",
                "city": "Liverpool",
                "capacity": -100,
                "club": self.club.id,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_stadium_club_relationship(self):
        self.assertEqual(self.stadium.club, self.club)


class StadiumCRUDTests(TestCase):

    def setUp(self):
        StadiumAPITests.setUp(self)

        self.list_url = self.url

        self.missing_url = (
            f"{self.list_url}999999/"
        )

        self.other_club = Club.objects.create(
            name="Arsenal",
            short_name="ARS",
            league=self.league,
            city="London",
            founded=1886,
            stadium_name="Emirates Stadium",
        )

        self.payload = {
            "name": "Emirates Stadium",
            "city": "London",
            "capacity": 60704,
            "opened": 2006,
            "club": self.other_club.pk,
        }

    def stadium_snapshot(self):
        return list(
            Stadium.objects.order_by("pk").values()
        )

    def database_snapshot(self):
        return {
            "stadiums": self.stadium_snapshot(),
            "clubs": list(
                Club.objects.order_by("pk").values()
            ),
            "leagues": list(
                League.objects.order_by("pk").values()
            ),
        }

    def assert_stadium_fields(self, stadium, payload):
        self.assertEqual(
            stadium.name,
            payload["name"],
        )

        self.assertEqual(
            stadium.city,
            payload["city"],
        )

        self.assertEqual(
            stadium.capacity,
            payload["capacity"],
        )

        self.assertEqual(
            stadium.opened,
            payload["opened"],
        )

        self.assertEqual(
            stadium.club_id,
            payload["club"],
        )

    def assert_response_fields(self, data, stadium):
        self.assertEqual(
            data["id"],
            stadium.pk,
        )

        self.assertEqual(
            data["name"],
            stadium.name,
        )

        self.assertEqual(
            data["city"],
            stadium.city,
        )

        self.assertEqual(
            data["capacity"],
            stadium.capacity,
        )

        self.assertEqual(
            data["opened"],
            stadium.opened,
        )

        self.assertEqual(
            data["club"],
            stadium.club_id,
        )

    def test_list_multiple_stadiums(self):
        second_stadium = Stadium.objects.create(
            name=self.payload["name"],
            city=self.payload["city"],
            capacity=self.payload["capacity"],
            opened=self.payload["opened"],
            club=self.other_club,
        )

        original = self.database_snapshot()

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)

        self.assertCountEqual(
            [
                item["id"]
                for item in response.data
            ],
            [
                self.stadium.pk,
                second_stadium.pk,
            ],
        )

        stadiums = {
            self.stadium.pk: self.stadium,
            second_stadium.pk: second_stadium,
        }

        for item in response.data:
            self.assert_response_fields(
                item,
                stadiums[item["id"]],
            )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_retrieve_complete_stadium_details(self):
        original = self.database_snapshot()

        response = self.client.get(
            self.detail_url
        )

        self.assertEqual(response.status_code, 200)

        self.assert_response_fields(
            response.data,
            self.stadium,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_retrieve_nonexistent_stadium(self):
        original = self.database_snapshot()

        response = self.client.get(
            self.missing_url
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_create_stadium_persists_all_fields(self):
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

        stadium = Stadium.objects.get(
            pk=response.data["id"]
        )

        self.assert_stadium_fields(
            stadium,
            self.payload,
        )

        self.assert_response_fields(
            response.data,
            stadium,
        )

        created_record = Stadium.objects.filter(
            pk=stadium.pk
        ).values().get()

        original["stadiums"].append(
            created_record
        )

        original["stadiums"].sort(
            key=lambda item: item["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_full_stadium_update(self):
        original = self.database_snapshot()

        payload = {
            "name": "Updated Anfield",
            "city": "Updated Liverpool",
            "capacity": 65000,
            "opened": 1885,
            "club": self.club.pk,
        }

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

        self.stadium.refresh_from_db()

        self.assert_stadium_fields(
            self.stadium,
            payload,
        )

        self.assert_response_fields(
            response.data,
            self.stadium,
        )

        for item in original["stadiums"]:
            if item["id"] == self.stadium.pk:
                item.update({
                    "name": payload["name"],
                    "city": payload["city"],
                    "capacity": payload["capacity"],
                    "opened": payload["opened"],
                    "club_id": payload["club"],
                })

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_partial_stadium_update(self):
        original = self.database_snapshot()

        response = self.client.patch(
            self.detail_url,
            {"capacity": 68000},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.stadium.refresh_from_db()

        self.assertEqual(
            self.stadium.capacity,
            68000,
        )

        self.assert_response_fields(
            response.data,
            self.stadium,
        )

        for item in original["stadiums"]:
            if item["id"] == self.stadium.pk:
                item["capacity"] = 68000

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_put_nonexistent_stadium(self):
        original = self.database_snapshot()

        response = self.client.put(
            self.missing_url,
            self.payload,
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_patch_nonexistent_stadium(self):
        original = self.database_snapshot()

        response = self.client.patch(
            self.missing_url,
            {"capacity": 70000},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_delete_preserves_unrelated_records(self):
        Stadium.objects.create(
            name=self.payload["name"],
            city=self.payload["city"],
            capacity=self.payload["capacity"],
            opened=self.payload["opened"],
            club=self.other_club,
        )

        original = self.database_snapshot()

        response = self.client.delete(
            self.detail_url
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Stadium.objects.filter(
                pk=self.stadium.pk
            ).exists()
        )

        original["stadiums"] = [
            item
            for item in original["stadiums"]
            if item["id"] != self.stadium.pk
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_delete_nonexistent_stadium(self):
        original = self.database_snapshot()

        response = self.client.delete(
            self.missing_url
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )


class StadiumRequiredOptionalFieldTests(TestCase):

    def setUp(self):
        StadiumCRUDTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(
            self
        )

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(
            self
        )

    def assert_invalid_creation(self, payload, field):
        original = self.database_snapshot()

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
            field,
            response.data,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_missing_field(self, field):
        payload = self.payload.copy()

        payload.pop(field)

        self.assert_invalid_creation(
            payload,
            field,
        )

    def assert_invalid_field(self, field, value):
        payload = self.payload.copy()

        payload[field] = value

        self.assert_invalid_creation(
            payload,
            field,
        )

    def assert_optional_creation(self, payload):
        original = self.database_snapshot()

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

        stadium = Stadium.objects.get(
            pk=response.data["id"]
        )

        self.assertIsNone(stadium.opened)

        expected_payload = self.payload.copy()
        expected_payload["opened"] = None

        StadiumCRUDTests.assert_stadium_fields(
            self,
            stadium,
            expected_payload,
        )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            stadium,
        )

        original["stadiums"].append(
            Stadium.objects.filter(
                pk=stadium.pk
            ).values().get()
        )

        original["stadiums"].sort(
            key=lambda item: item["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_stadium_changes(self, original, changes):
        for item in original["stadiums"]:
            if item["id"] == self.stadium.pk:
                item.update(changes)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_missing_name(self):
        self.assert_missing_field("name")

    def test_missing_city(self):
        self.assert_missing_field("city")

    def test_missing_capacity(self):
        self.assert_missing_field("capacity")

    def test_missing_club(self):
        self.assert_missing_field("club")

    def test_empty_name(self):
        self.assert_invalid_field("name", "")

    def test_empty_city(self):
        self.assert_invalid_field("city", "")

    def test_null_name(self):
        self.assert_invalid_field("name", None)

    def test_null_city(self):
        self.assert_invalid_field("city", None)

    def test_null_capacity(self):
        self.assert_invalid_field("capacity", None)

    def test_null_club(self):
        self.assert_invalid_field("club", None)

    def test_omitted_opened(self):
        payload = self.payload.copy()

        payload.pop("opened")

        self.assert_optional_creation(payload)

    def test_null_opened(self):
        payload = self.payload.copy()

        payload["opened"] = None

        self.assert_optional_creation(payload)

    def test_all_required_fields_missing(self):
        original = self.database_snapshot()

        response = self.client.post(
            self.list_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        for field in (
            "name",
            "city",
            "capacity",
            "club",
        ):
            self.assertIn(
                field,
                response.data,
            )

        self.assertNotIn(
            "opened",
            response.data,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_put_missing_required_fields(self):
        original = self.database_snapshot()

        response = self.client.put(
            self.detail_url,
            {"opened": 1900},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        for field in (
            "name",
            "city",
            "capacity",
            "club",
        ):
            self.assertIn(
                field,
                response.data,
            )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_patch_omits_required_fields(self):
        original = self.database_snapshot()

        response = self.client.patch(
            self.detail_url,
            {"opened": 1885},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.stadium.refresh_from_db()

        self.assertEqual(
            self.stadium.opened,
            1885,
        )

        self.assert_stadium_changes(
            original,
            {"opened": 1885},
        )

    def test_patch_clears_opened(self):
        original = self.database_snapshot()

        response = self.client.patch(
            self.detail_url,
            {"opened": None},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.stadium.refresh_from_db()

        self.assertIsNone(
            self.stadium.opened
        )

        self.assertIsNone(
            response.data["opened"]
        )

        self.assert_stadium_changes(
            original,
            {"opened": None},
        )

    def test_put_omits_opened(self):
        original = self.database_snapshot()

        original_opened = self.stadium.opened

        payload = {
            "name": self.stadium.name,
            "city": self.stadium.city,
            "capacity": 65000,
            "club": self.club.pk,
        }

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

        self.stadium.refresh_from_db()

        self.assertEqual(
            self.stadium.opened,
            original_opened,
        )

        self.assert_stadium_changes(
            original,
            {"capacity": 65000},
        )


class StadiumNameValidationTests(TestCase):

    def setUp(self):
        StadiumCRUDTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def assert_invalid_name(self, value):
        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["name"] = value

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

        self.assertIn("name", response.data)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_valid_name(self, value, expected=None):
        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["name"] = value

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

        stadium = Stadium.objects.get(
            pk=response.data["id"]
        )

        expected_payload = payload.copy()

        expected_payload["name"] = (
            value if expected is None else expected
        )

        StadiumCRUDTests.assert_stadium_fields(
            self,
            stadium,
            expected_payload,
        )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            stadium,
        )

        original["stadiums"].append(
            Stadium.objects.filter(
                pk=stadium.pk
            ).values().get()
        )

        original["stadiums"].sort(
            key=lambda item: item["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_name_update(
        self,
        method,
        value,
        expected_status,
        expected_name=None,
    ):
        original = self.database_snapshot()

        if method == "put":
            payload = {
                "name": value,
                "city": self.stadium.city,
                "capacity": self.stadium.capacity,
                "opened": self.stadium.opened,
                "club": self.club.pk,
            }
        else:
            payload = {"name": value}

        request = getattr(self.client, method)

        response = request(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            expected_status,
            response.data,
        )

        if expected_status == 400:
            self.assertIn("name", response.data)

        else:
            self.stadium.refresh_from_db()

            expected = (
                value
                if expected_name is None
                else expected_name
            )

            self.assertEqual(
                self.stadium.name,
                expected,
            )

            StadiumCRUDTests.assert_response_fields(
                self,
                response.data,
                self.stadium,
            )

            for item in original["stadiums"]:
                if item["id"] == self.stadium.pk:
                    item["name"] = expected

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_valid_stadium_name(self):
        self.assert_valid_name(
            "Emirates Stadium"
        )

    def test_maximum_length_name(self):
        self.assert_valid_name("A" * 150)

    def test_excessive_length_name(self):
        self.assert_invalid_name("A" * 151)

    def test_whitespace_only_name(self):
        for value in ("   ", "\t", "\n", " \t\n "):
            with self.subTest(value=value):
                self.assert_invalid_name(value)

    def test_name_surrounding_whitespace_trimmed(self):
        self.assert_valid_name(
            "  Emirates Stadium  ",
            "Emirates Stadium",
        )

    def test_international_stadium_name(self):
        self.assert_valid_name(
            "Estádio José Alvalade"
        )

    def test_name_with_punctuation_and_numbers(self):
        self.assert_valid_name(
            "St. James' Park - Arena 2"
        )

    def test_duplicate_name_different_clubs(self):
        self.assert_valid_name(
            self.stadium.name
        )

    def test_patch_invalid_name(self):
        for value in ("", "   ", None, "A" * 151):
            with self.subTest(value=value):
                self.assert_name_update(
                    "patch",
                    value,
                    400,
                )

    def test_put_invalid_name(self):
        for value in ("", "   ", None, "A" * 151):
            with self.subTest(value=value):
                self.assert_name_update(
                    "put",
                    value,
                    400,
                )

    def test_patch_valid_name(self):
        self.assert_name_update(
            "patch",
            "  Updated Anfield  ",
            200,
            "Updated Anfield",
        )

    def test_put_valid_name(self):
        self.assert_name_update(
            "put",
            "Anfield Stadium",
            200,
        )


class StadiumCityValidationTests(TestCase):

    def setUp(self):
        StadiumCRUDTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def assert_invalid_city(self, value):
        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["city"] = value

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

        self.assertIn("city", response.data)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_valid_city(self, value, expected=None):
        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["city"] = value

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

        stadium = Stadium.objects.get(
            pk=response.data["id"]
        )

        expected_payload = payload.copy()

        expected_payload["city"] = (
            value if expected is None else expected
        )

        StadiumCRUDTests.assert_stadium_fields(
            self,
            stadium,
            expected_payload,
        )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            stadium,
        )

        original["stadiums"].append(
            Stadium.objects.filter(
                pk=stadium.pk
            ).values().get()
        )

        original["stadiums"].sort(
            key=lambda item: item["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_city_update(
        self,
        method,
        value,
        expected_status,
        expected_city=None,
    ):
        original = self.database_snapshot()

        if method == "put":
            payload = {
                "name": self.stadium.name,
                "city": value,
                "capacity": self.stadium.capacity,
                "opened": self.stadium.opened,
                "club": self.club.pk,
            }
        else:
            payload = {"city": value}

        request = getattr(self.client, method)

        response = request(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            expected_status,
            response.data,
        )

        if expected_status == 400:
            self.assertIn("city", response.data)

        else:
            self.stadium.refresh_from_db()

            expected = (
                value
                if expected_city is None
                else expected_city
            )

            self.assertEqual(
                self.stadium.city,
                expected,
            )

            StadiumCRUDTests.assert_response_fields(
                self,
                response.data,
                self.stadium,
            )

            for item in original["stadiums"]:
                if item["id"] == self.stadium.pk:
                    item["city"] = expected

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_valid_city(self):
        self.assert_valid_city("London")

    def test_maximum_length_city(self):
        self.assert_valid_city("A" * 100)

    def test_excessive_length_city(self):
        self.assert_invalid_city("A" * 101)

    def test_whitespace_only_city(self):
        for value in ("   ", "\t", "\n", " \t\n "):
            with self.subTest(value=value):
                self.assert_invalid_city(value)

    def test_city_surrounding_whitespace_trimmed(self):
        self.assert_valid_city(
            "  London  ",
            "London",
        )

    def test_international_city_characters(self):
        self.assert_valid_city("São Paulo")

    def test_city_with_punctuation(self):
        self.assert_valid_city("Saint-Étienne")

    def test_multiple_stadiums_same_city(self):
        self.assert_valid_city(
            self.stadium.city
        )

    def test_patch_invalid_city(self):
        for value in ("", "   ", None, "A" * 101):
            with self.subTest(value=value):
                self.assert_city_update(
                    "patch",
                    value,
                    400,
                )

    def test_put_invalid_city(self):
        for value in ("", "   ", None, "A" * 101):
            with self.subTest(value=value):
                self.assert_city_update(
                    "put",
                    value,
                    400,
                )

    def test_patch_valid_city(self):
        self.assert_city_update(
            "patch",
            "  Manchester  ",
            200,
            "Manchester",
        )

    def test_put_valid_city(self):
        self.assert_city_update(
            "put",
            "Birmingham",
            200,
        )


class StadiumCapacityValidationTests(TestCase):

    def setUp(self):
        StadiumCRUDTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def assert_invalid_capacity(self, value):
        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["capacity"] = value

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            getattr(response, "data", None),
        )

        self.assertIn(
            "capacity",
            response.data,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_valid_capacity(
        self,
        value,
        expected=None,
    ):
        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["capacity"] = value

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

        stadium = Stadium.objects.get(
            pk=response.data["id"]
        )

        expected_payload = payload.copy()

        expected_payload["capacity"] = (
            value if expected is None else expected
        )

        StadiumCRUDTests.assert_stadium_fields(
            self,
            stadium,
            expected_payload,
        )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            stadium,
        )

        original["stadiums"].append(
            Stadium.objects.filter(
                pk=stadium.pk
            ).values().get()
        )

        original["stadiums"].sort(
            key=lambda item: item["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_capacity_update(
        self,
        method,
        value,
        expected_status,
        expected_capacity=None,
    ):
        original = self.database_snapshot()

        if method == "put":
            payload = {
                "name": self.stadium.name,
                "city": self.stadium.city,
                "capacity": value,
                "opened": self.stadium.opened,
                "club": self.club.pk,
            }
        else:
            payload = {"capacity": value}

        request = getattr(self.client, method)

        response = request(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            expected_status,
            getattr(response, "data", None),
        )

        if expected_status == 400:
            self.assertIn(
                "capacity",
                response.data,
            )

        else:
            self.stadium.refresh_from_db()

            expected = (
                value
                if expected_capacity is None
                else expected_capacity
            )

            self.assertEqual(
                self.stadium.capacity,
                expected,
            )

            StadiumCRUDTests.assert_response_fields(
                self,
                response.data,
                self.stadium,
            )

            for item in original["stadiums"]:
                if item["id"] == self.stadium.pk:
                    item["capacity"] = expected

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_valid_capacity(self):
        self.assert_valid_capacity(60704)

    def test_minimum_capacity(self):
        self.assert_valid_capacity(1)

    def test_zero_capacity(self):
        self.assert_invalid_capacity(0)

    def test_negative_capacity(self):
        for value in (-1, -50000):
            with self.subTest(value=value):
                self.assert_invalid_capacity(value)

    def test_fractional_capacity(self):
        for value in (50000.5, "50000.5"):
            with self.subTest(value=value):
                self.assert_invalid_capacity(value)

    def test_non_numeric_capacity(self):
        for value in ("invalid", "sixty thousand", ""):
            with self.subTest(value=value):
                self.assert_invalid_capacity(value)

    def test_numeric_string_capacity(self):
        self.assert_valid_capacity(
            "60000",
            60000,
        )

    def test_boolean_capacity(self):
        for value in (True, False):
            with self.subTest(value=value):
                self.assert_invalid_capacity(value)

    def test_maximum_supported_capacity(self):
        self.assert_valid_capacity(
            2147483647
        )

    def test_capacity_exceeds_database_limit(self):
        self.assert_invalid_capacity(
            2147483648
        )

    def test_patch_invalid_capacity(self):
        for value in (
            0,
            -1,
            None,
            50000.5,
            "invalid",
            True,
            2147483648,
        ):
            with self.subTest(value=value):
                self.assert_capacity_update(
                    "patch",
                    value,
                    400,
                )

    def test_put_invalid_capacity(self):
        for value in (
            0,
            -1,
            None,
            50000.5,
            "invalid",
            True,
            2147483648,
        ):
            with self.subTest(value=value):
                self.assert_capacity_update(
                    "put",
                    value,
                    400,
                )

    def test_patch_valid_capacity(self):
        self.assert_capacity_update(
            "patch",
            70000,
            200,
        )

    def test_put_valid_capacity(self):
        self.assert_capacity_update(
            "put",
            80000,
            200,
        )


class StadiumOpeningYearValidationTests(TestCase):

    def setUp(self):
        from django.utils import timezone

        StadiumCRUDTests.setUp(self)

        self.current_year = timezone.now().year

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def assert_invalid_opened(self, value):
        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["opened"] = value

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            getattr(response, "data", None),
        )

        self.assertIn(
            "opened",
            response.data,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_valid_opened(
        self,
        value,
        expected=None,
    ):
        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["opened"] = value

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

        stadium = Stadium.objects.get(
            pk=response.data["id"]
        )

        expected_payload = payload.copy()

        expected_payload["opened"] = (
            value if expected is None else expected
        )

        StadiumCRUDTests.assert_stadium_fields(
            self,
            stadium,
            expected_payload,
        )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            stadium,
        )

        original["stadiums"].append(
            Stadium.objects.filter(
                pk=stadium.pk
            ).values().get()
        )

        original["stadiums"].sort(
            key=lambda item: item["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_opened_update(
        self,
        method,
        value,
        expected_status,
        expected_opened=None,
    ):
        original = self.database_snapshot()

        if method == "put":
            payload = {
                "name": self.stadium.name,
                "city": self.stadium.city,
                "capacity": self.stadium.capacity,
                "opened": value,
                "club": self.club.pk,
            }
        else:
            payload = {"opened": value}

        request = getattr(self.client, method)

        response = request(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            expected_status,
            getattr(response, "data", None),
        )

        if expected_status == 400:
            self.assertIn(
                "opened",
                response.data,
            )

        else:
            self.stadium.refresh_from_db()

            expected = (
                value
                if expected_opened is None
                else expected_opened
            )

            self.assertEqual(
                self.stadium.opened,
                expected,
            )

            StadiumCRUDTests.assert_response_fields(
                self,
                response.data,
                self.stadium,
            )

            for item in original["stadiums"]:
                if item["id"] == self.stadium.pk:
                    item["opened"] = expected

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_valid_historical_opening_year(self):
        self.assert_valid_opened(2006)

    def test_current_opening_year(self):
        self.assert_valid_opened(
            self.current_year
        )

    def test_future_opening_year(self):
        self.assert_invalid_opened(
            self.current_year + 1
        )

    def test_zero_opening_year(self):
        self.assert_invalid_opened(0)

    def test_negative_opening_year(self):
        for value in (-1, -1900):
            with self.subTest(value=value):
                self.assert_invalid_opened(value)

    def test_fractional_opening_year(self):
        for value in (2006.5, "2006.5"):
            with self.subTest(value=value):
                self.assert_invalid_opened(value)

    def test_non_numeric_opening_year(self):
        for value in ("invalid", "unknown", ""):
            with self.subTest(value=value):
                self.assert_invalid_opened(value)

    def test_numeric_string_opening_year(self):
        self.assert_valid_opened(
            "2006",
            2006,
        )

    def test_boolean_opening_year(self):
        for value in (True, False):
            with self.subTest(value=value):
                self.assert_invalid_opened(value)

    def test_opening_year_exceeds_database_limit(self):
        self.assert_invalid_opened(
            2147483648
        )

    def test_patch_invalid_opening_year(self):
        for value in (
            0,
            -1,
            self.current_year + 1,
            2006.5,
            "invalid",
            True,
            2147483648,
        ):
            with self.subTest(value=value):
                self.assert_opened_update(
                    "patch",
                    value,
                    400,
                )

    def test_put_invalid_opening_year(self):
        for value in (
            0,
            -1,
            self.current_year + 1,
            2006.5,
            "invalid",
            True,
            2147483648,
        ):
            with self.subTest(value=value):
                self.assert_opened_update(
                    "put",
                    value,
                    400,
                )

    def test_patch_valid_opening_year(self):
        self.assert_opened_update(
            "patch",
            1885,
            200,
        )

    def test_put_valid_opening_year(self):
        self.assert_opened_update(
            "put",
            1900,
            200,
        )

    def test_opened_before_club_founding(self):
        self.assert_valid_opened(
            self.other_club.founded - 5
        )

    def test_opened_after_club_founding(self):
        self.assert_valid_opened(
            self.other_club.founded + 10
        )


class StadiumCombinedAttributeValidationTests(TestCase):

    def setUp(self):
        from django.utils import timezone

        StadiumCRUDTests.setUp(self)

        self.current_year = timezone.now().year

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def valid_attributes(self):
        return {
            "name": "Updated Stadium",
            "city": "London",
            "capacity": 75000,
            "opened": 2006,
        }

    def invalid_attributes(self):
        return {
            "name": "   ",
            "city": "A" * 101,
            "capacity": 0,
            "opened": self.current_year + 1,
        }

    def assert_invalid_request(
        self,
        method,
        changes,
        expected_fields,
    ):
        original = self.database_snapshot()

        if method == "post":
            url = self.list_url
            payload = self.payload.copy()

        elif method == "put":
            url = self.detail_url
            payload = {
                "name": self.stadium.name,
                "city": self.stadium.city,
                "capacity": self.stadium.capacity,
                "opened": self.stadium.opened,
                "club": self.club.pk,
            }

        else:
            url = self.detail_url
            payload = {}

        payload.update(changes)

        request = getattr(self.client, method)

        response = request(
            url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertEqual(
            set(response.data.keys()),
            set(expected_fields),
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_valid_update(self, method, changes):
        original = self.database_snapshot()

        if method == "put":
            payload = {
                "name": self.stadium.name,
                "city": self.stadium.city,
                "capacity": self.stadium.capacity,
                "opened": self.stadium.opened,
                "club": self.club.pk,
            }
        else:
            payload = {}

        payload.update(changes)

        request = getattr(self.client, method)

        response = request(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.stadium.refresh_from_db()

        for field, value in changes.items():
            self.assertEqual(
                getattr(self.stadium, field),
                value,
            )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            self.stadium,
        )

        for item in original["stadiums"]:
            if item["id"] == self.stadium.pk:
                item.update(changes)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_create_all_valid_attributes(self):
        original = self.database_snapshot()

        payload = self.payload.copy()
        payload.update(self.valid_attributes())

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

        stadium = Stadium.objects.get(
            pk=response.data["id"]
        )

        StadiumCRUDTests.assert_stadium_fields(
            self,
            stadium,
            payload,
        )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            stadium,
        )

        original["stadiums"].append(
            Stadium.objects.filter(
                pk=stadium.pk
            ).values().get()
        )

        original["stadiums"].sort(
            key=lambda item: item["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_create_all_invalid_attributes(self):
        self.assert_invalid_request(
            "post",
            self.invalid_attributes(),
            ("name", "city", "capacity", "opened"),
        )

    def test_create_invalid_capacity_and_opened(self):
        self.assert_invalid_request(
            "post",
            {
                "capacity": 0,
                "opened": self.current_year + 1,
            },
            ("capacity", "opened"),
        )

    def test_create_invalid_name_and_city(self):
        self.assert_invalid_request(
            "post",
            {
                "name": "   ",
                "city": "A" * 101,
            },
            ("name", "city"),
        )

    def test_create_mixed_valid_invalid_attributes(self):
        self.assert_invalid_request(
            "post",
            {
                "name": "New Stadium",
                "city": "London",
                "capacity": 0,
                "opened": 2006,
            },
            ("capacity",),
        )

    def test_patch_multiple_valid_attributes(self):
        self.assert_valid_update(
            "patch",
            self.valid_attributes(),
        )

    def test_patch_multiple_invalid_attributes(self):
        self.assert_invalid_request(
            "patch",
            self.invalid_attributes(),
            ("name", "city", "capacity", "opened"),
        )

    def test_patch_valid_name_invalid_capacity(self):
        self.assert_invalid_request(
            "patch",
            {
                "name": "Renamed Stadium",
                "capacity": 0,
            },
            ("capacity",),
        )

    def test_patch_valid_capacity_invalid_opened(self):
        self.assert_invalid_request(
            "patch",
            {
                "capacity": 80000,
                "opened": self.current_year + 1,
            },
            ("opened",),
        )

    def test_put_all_valid_attributes(self):
        self.assert_valid_update(
            "put",
            self.valid_attributes(),
        )

    def test_put_multiple_invalid_attributes(self):
        self.assert_invalid_request(
            "put",
            self.invalid_attributes(),
            ("name", "city", "capacity", "opened"),
        )

    def test_put_valid_attributes_invalid_opened(self):
        changes = self.valid_attributes()
        changes["opened"] = self.current_year + 1

        self.assert_invalid_request(
            "put",
            changes,
            ("opened",),
        )


class StadiumClubValidationTests(TestCase):

    def setUp(self):
        from clubs.models import Club

        StadiumCRUDTests.setUp(self)

        self.occupied_club = Club.objects.create(
            name="Chelsea",
            short_name="CHE",
            city="London",
            founded=1905,
            stadium_name="Stamford Bridge",
            league=self.club.league,
        )

        self.other_stadium = Stadium.objects.create(
            name="Stamford Bridge",
            city="London",
            capacity=40341,
            opened=1877,
            club=self.occupied_club,
        )

        self.missing_club_id = 999999

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def assert_invalid_club_create(self, value):
        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["club"] = value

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

        self.assertIn("club", response.data)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_valid_club_create(self, value):
        original = self.database_snapshot()

        payload = self.payload.copy()
        payload["club"] = value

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

        stadium = Stadium.objects.get(
            pk=response.data["id"]
        )

        expected = payload.copy()
        expected["club"] = int(value)

        StadiumCRUDTests.assert_stadium_fields(
            self,
            stadium,
            expected,
        )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            stadium,
        )

        original["stadiums"].append(
            Stadium.objects.filter(
                pk=stadium.pk
            ).values().get()
        )

        original["stadiums"].sort(
            key=lambda item: item["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_club_update(
        self,
        method,
        value,
        expected_status,
        extra_changes=None,
    ):
        original = self.database_snapshot()

        if method == "put":
            payload = {
                "name": self.stadium.name,
                "city": self.stadium.city,
                "capacity": self.stadium.capacity,
                "opened": self.stadium.opened,
                "club": value,
            }
        else:
            payload = {"club": value}

        if extra_changes:
            payload.update(extra_changes)

        request = getattr(self.client, method)

        response = request(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            expected_status,
            response.data,
        )

        if expected_status == 400:
            self.assertIn("club", response.data)

        else:
            self.stadium.refresh_from_db()

            self.assertEqual(
                self.stadium.club_id,
                int(value),
            )

            StadiumCRUDTests.assert_response_fields(
                self,
                response.data,
                self.stadium,
            )

            for item in original["stadiums"]:
                if item["id"] == self.stadium.pk:
                    item["club_id"] = int(value)

                    if extra_changes:
                        item.update(extra_changes)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_create_stadium_available_club(self):
        self.assert_valid_club_create(
            self.other_club.pk
        )

    def test_create_stadium_occupied_club(self):
        for club_id in (
            self.club.pk,
            self.occupied_club.pk,
        ):
            with self.subTest(club_id=club_id):
                self.assert_invalid_club_create(
                    club_id
                )

    def test_create_stadium_nonexistent_club(self):
        self.assert_invalid_club_create(
            self.missing_club_id
        )

    def test_create_stadium_zero_club_id(self):
        self.assert_invalid_club_create(0)

    def test_create_stadium_negative_club_id(self):
        self.assert_invalid_club_create(-1)

    def test_create_stadium_invalid_club_type(self):
        for value in (
            "invalid",
            [],
            {},
            True,
            False,
        ):
            with self.subTest(value=value):
                self.assert_invalid_club_create(value)

    def test_create_stadium_numeric_string_club_id(self):
        self.assert_valid_club_create(
            str(self.other_club.pk)
        )

    def test_patch_retains_current_club(self):
        self.assert_club_update(
            "patch",
            self.club.pk,
            200,
        )

    def test_put_retains_current_club(self):
        self.assert_club_update(
            "put",
            self.club.pk,
            200,
        )

    def test_patch_reassigns_available_club(self):
        self.assert_club_update(
            "patch",
            self.other_club.pk,
            200,
        )

    def test_put_reassigns_available_club(self):
        self.assert_club_update(
            "put",
            self.other_club.pk,
            200,
        )

    def test_patch_rejects_occupied_club(self):
        self.assert_club_update(
            "patch",
            self.occupied_club.pk,
            400,
        )

    def test_put_rejects_occupied_club(self):
        self.assert_club_update(
            "put",
            self.occupied_club.pk,
            400,
        )

    def test_patch_rejects_nonexistent_club(self):
        self.assert_club_update(
            "patch",
            self.missing_club_id,
            400,
        )

    def test_put_rejects_nonexistent_club(self):
        self.assert_club_update(
            "put",
            self.missing_club_id,
            400,
        )

    def test_invalid_reassignment_preserves_attributes(self):
        for method in ("patch", "put"):
            with self.subTest(method=method):
                self.assert_club_update(
                    method,
                    self.occupied_club.pk,
                    400,
                    extra_changes={
                        "name": "Renamed Stadium",
                        "city": "Manchester",
                        "capacity": 90000,
                        "opened": 2010,
                    },
                )


class StadiumClubFilteringTests(TestCase):

    def setUp(self):
        StadiumClubValidationTests.setUp(self)

        self.missing_club_id = 999999

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def assert_filtered_stadiums(
        self,
        params,
        expected_ids,
    ):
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

        self.assertCountEqual(
            [item["id"] for item in response.data],
            expected_ids,
        )

        for item in response.data:
            stadium = Stadium.objects.get(
                pk=item["id"]
            )

            StadiumCRUDTests.assert_response_fields(
                self,
                item,
                stadium,
            )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_invalid_club_filter(self, value):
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

    def test_filter_by_existing_club(self):
        self.assert_filtered_stadiums(
            {"club": self.club.pk},
            [self.stadium.pk],
        )

    def test_filter_by_another_club(self):
        self.assert_filtered_stadiums(
            {"club": self.occupied_club.pk},
            [self.other_stadium.pk],
        )

    def test_filter_club_without_stadium(self):
        self.assert_filtered_stadiums(
            {"club": self.other_club.pk},
            [],
        )

    def test_filter_nonexistent_club(self):
        self.assert_filtered_stadiums(
            {"club": self.missing_club_id},
            [],
        )

    def test_filter_zero_club_id(self):
        self.assert_invalid_club_filter("0")

    def test_filter_negative_club_id(self):
        self.assert_invalid_club_filter("-1")

    def test_filter_fractional_club_id(self):
        for value in ("1.5", "2.75"):
            with self.subTest(value=value):
                self.assert_invalid_club_filter(value)

    def test_filter_non_numeric_club_id(self):
        for value in ("invalid", "abc", "null"):
            with self.subTest(value=value):
                self.assert_invalid_club_filter(value)

    def test_filter_boolean_club_id(self):
        for value in ("true", "false"):
            with self.subTest(value=value):
                self.assert_invalid_club_filter(value)

    def test_filter_club_id_exceeds_database_limit(self):
        self.assert_invalid_club_filter(
            "9223372036854775808"
        )

    def test_filter_numeric_string_club_id(self):
        self.assert_filtered_stadiums(
            {"club": str(self.club.pk)},
            [self.stadium.pk],
        )

    def test_empty_club_filter(self):
        self.assert_filtered_stadiums(
            {"club": ""},
            [
                self.stadium.pk,
                self.other_stadium.pk,
            ],
        )

    def test_omitted_club_filter(self):
        self.assert_filtered_stadiums(
            {},
            [
                self.stadium.pk,
                self.other_stadium.pk,
            ],
        )


class StadiumCityFilteringTests(TestCase):

    def setUp(self):
        StadiumClubFilteringTests.setUp(self)

        self.third_stadium = Stadium.objects.create(
            name="Emirates Stadium",
            city="London",
            capacity=60704,
            opened=2006,
            club=self.other_club,
        )

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def assert_filtered_stadiums(
        self,
        params,
        expected_ids,
    ):
        return StadiumClubFilteringTests.assert_filtered_stadiums(
            self,
            params,
            expected_ids,
        )

    def all_stadium_ids(self):
        return [
            self.stadium.pk,
            self.other_stadium.pk,
            self.third_stadium.pk,
        ]

    def assert_invalid_city_filter(self, value):
        original = self.database_snapshot()

        response = self.client.get(
            self.list_url,
            {"city": value},
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn(
            "city",
            response.data,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_filter_existing_city(self):
        self.assert_filtered_stadiums(
            {"city": "Liverpool"},
            [self.stadium.pk],
        )

    def test_filter_city_multiple_stadiums(self):
        self.assert_filtered_stadiums(
            {"city": "London"},
            [
                self.other_stadium.pk,
                self.third_stadium.pk,
            ],
        )

    def test_filter_city_lowercase(self):
        self.assert_filtered_stadiums(
            {"city": "liverpool"},
            [self.stadium.pk],
        )

    def test_filter_city_uppercase(self):
        self.assert_filtered_stadiums(
            {"city": "LIVERPOOL"},
            [self.stadium.pk],
        )

    def test_filter_city_mixed_case(self):
        self.assert_filtered_stadiums(
            {"city": "LiVeRpOoL"},
            [self.stadium.pk],
        )

    def test_filter_city_surrounding_whitespace(self):
        self.assert_filtered_stadiums(
            {"city": "  Liverpool  "},
            [self.stadium.pk],
        )

    def test_filter_nonexistent_city(self):
        self.assert_filtered_stadiums(
            {"city": "Unknown City"},
            [],
        )

    def test_filter_city_does_not_match_partial_name(self):
        for value in ("Liver", "pool", "London City"):
            with self.subTest(value=value):
                self.assert_filtered_stadiums(
                    {"city": value},
                    [],
                )

    def test_filter_international_city(self):
        self.third_stadium.city = "São Paulo"
        self.third_stadium.save(update_fields=["city"])

        self.assert_filtered_stadiums(
            {"city": "São Paulo"},
            [self.third_stadium.pk],
        )

    def test_filter_city_with_punctuation(self):
        self.third_stadium.city = "St. Albans"
        self.third_stadium.save(update_fields=["city"])

        self.assert_filtered_stadiums(
            {"city": "St. Albans"},
            [self.third_stadium.pk],
        )

    def test_filter_maximum_length_city(self):
        city = "A" * 100

        self.third_stadium.city = city
        self.third_stadium.save(update_fields=["city"])

        self.assert_filtered_stadiums(
            {"city": city},
            [self.third_stadium.pk],
        )

    def test_filter_excessive_length_city(self):
        self.assert_invalid_city_filter(
            "A" * 101
        )

    def test_filter_whitespace_only_city(self):
        for value in (" ", "   ", "\t", "\n"):
            with self.subTest(value=value):
                self.assert_invalid_city_filter(value)

    def test_empty_city_filter(self):
        self.assert_filtered_stadiums(
            {"city": ""},
            self.all_stadium_ids(),
        )

    def test_omitted_city_filter(self):
        self.assert_filtered_stadiums(
            {},
            self.all_stadium_ids(),
        )


class StadiumLeagueFilteringTests(TestCase):

    def setUp(self):
        from clubs.models import Club
        from leagues.models import League

        StadiumCityFilteringTests.setUp(self)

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

        self.league_without_stadiums = League.objects.create(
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

        self.club_without_stadium = Club.objects.create(
            name="AC Milan",
            short_name="MIL",
            city="Milan",
            founded=1899,
            stadium_name="San Siro",
            league=self.league_without_stadiums,
        )

        self.spanish_stadium = Stadium.objects.create(
            name="Camp Nou",
            city="Barcelona",
            capacity=99354,
            opened=1957,
            club=self.spanish_club,
        )

        self.missing_league_id = 999999

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def assert_filtered_stadiums(
        self,
        params,
        expected_ids,
    ):
        return StadiumClubFilteringTests.assert_filtered_stadiums(
            self,
            params,
            expected_ids,
        )

    def all_stadium_ids(self):
        return [
            self.stadium.pk,
            self.other_stadium.pk,
            self.third_stadium.pk,
            self.spanish_stadium.pk,
        ]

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

    def test_filter_existing_league(self):
        self.assert_filtered_stadiums(
            {"league": self.club.league_id},
            [
                self.stadium.pk,
                self.other_stadium.pk,
                self.third_stadium.pk,
            ],
        )

    def test_filter_another_league(self):
        self.assert_filtered_stadiums(
            {"league": self.spanish_league.pk},
            [self.spanish_stadium.pk],
        )

    def test_filter_league_without_clubs(self):
        self.assert_filtered_stadiums(
            {"league": self.empty_league.pk},
            [],
        )

    def test_filter_league_without_stadiums(self):
        self.assert_filtered_stadiums(
            {"league": self.league_without_stadiums.pk},
            [],
        )

    def test_filter_nonexistent_league(self):
        self.assert_filtered_stadiums(
            {"league": self.missing_league_id},
            [],
        )

    def test_filter_zero_league_id(self):
        self.assert_invalid_league_filter("0")

    def test_filter_negative_league_id(self):
        self.assert_invalid_league_filter("-1")

    def test_filter_fractional_league_id(self):
        for value in ("1.5", "2.75"):
            with self.subTest(value=value):
                self.assert_invalid_league_filter(value)

    def test_filter_non_numeric_league_id(self):
        for value in ("invalid", "abc", "null"):
            with self.subTest(value=value):
                self.assert_invalid_league_filter(value)

    def test_filter_boolean_league_id(self):
        for value in ("true", "false"):
            with self.subTest(value=value):
                self.assert_invalid_league_filter(value)

    def test_filter_league_id_exceeds_database_limit(self):
        self.assert_invalid_league_filter(
            "9223372036854775808"
        )

    def test_filter_numeric_string_league_id(self):
        self.assert_filtered_stadiums(
            {"league": str(self.spanish_league.pk)},
            [self.spanish_stadium.pk],
        )

    def test_empty_league_filter(self):
        self.assert_filtered_stadiums(
            {"league": ""},
            self.all_stadium_ids(),
        )

    def test_omitted_league_filter(self):
        self.assert_filtered_stadiums(
            {},
            self.all_stadium_ids(),
        )


class StadiumCombinedFilteringTests(TestCase):

    def setUp(self):
        StadiumLeagueFilteringTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def all_stadium_ids(self):
        return StadiumLeagueFilteringTests.all_stadium_ids(
            self
        )

    def assert_filtered_stadiums(
        self,
        params,
        expected_ids,
    ):
        return StadiumClubFilteringTests.assert_filtered_stadiums(
            self,
            params,
            expected_ids,
        )

    def assert_invalid_combined_filter(
        self,
        params,
        expected_field,
    ):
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

        self.assertIn(
            expected_field,
            response.data,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_combined_club_and_city_match(self):
        self.assert_filtered_stadiums(
            {
                "club": self.club.pk,
                "city": "Liverpool",
            },
            [self.stadium.pk],
        )

    def test_combined_club_and_city_conflict(self):
        self.assert_filtered_stadiums(
            {
                "club": self.club.pk,
                "city": "London",
            },
            [],
        )

    def test_combined_club_and_league_match(self):
        self.assert_filtered_stadiums(
            {
                "club": self.spanish_club.pk,
                "league": self.spanish_league.pk,
            },
            [self.spanish_stadium.pk],
        )

    def test_combined_club_and_league_conflict(self):
        self.assert_filtered_stadiums(
            {
                "club": self.club.pk,
                "league": self.spanish_league.pk,
            },
            [],
        )

    def test_combined_city_and_league_match(self):
        self.assert_filtered_stadiums(
            {
                "city": "London",
                "league": self.club.league_id,
            },
            [
                self.other_stadium.pk,
                self.third_stadium.pk,
            ],
        )

    def test_combined_city_and_league_conflict(self):
        self.assert_filtered_stadiums(
            {
                "city": "London",
                "league": self.spanish_league.pk,
            },
            [],
        )

    def test_all_three_filters_match(self):
        self.assert_filtered_stadiums(
            {
                "club": self.club.pk,
                "city": "Liverpool",
                "league": self.club.league_id,
            },
            [self.stadium.pk],
        )

    def test_all_three_filters_conflicting_city(self):
        self.assert_filtered_stadiums(
            {
                "club": self.club.pk,
                "city": "London",
                "league": self.club.league_id,
            },
            [],
        )

    def test_all_three_filters_conflicting_league(self):
        self.assert_filtered_stadiums(
            {
                "club": self.club.pk,
                "city": "Liverpool",
                "league": self.spanish_league.pk,
            },
            [],
        )

    def test_combined_filters_normalized_values(self):
        self.assert_filtered_stadiums(
            {
                "club": str(self.club.pk),
                "city": "  LiVeRpOoL  ",
                "league": str(self.club.league_id),
            },
            [self.stadium.pk],
        )

    def test_combined_nonexistent_club(self):
        self.assert_filtered_stadiums(
            {
                "club": self.missing_club_id,
                "city": "Liverpool",
                "league": self.club.league_id,
            },
            [],
        )

    def test_combined_nonexistent_city(self):
        self.assert_filtered_stadiums(
            {
                "club": self.club.pk,
                "city": "Unknown City",
                "league": self.club.league_id,
            },
            [],
        )

    def test_combined_nonexistent_league(self):
        self.assert_filtered_stadiums(
            {
                "club": self.club.pk,
                "city": "Liverpool",
                "league": self.missing_league_id,
            },
            [],
        )

    def test_combined_invalid_club_filter(self):
        for value in (
            "0",
            "-1",
            "invalid",
            "1.5",
            "true",
            "9223372036854775808",
        ):
            with self.subTest(value=value):
                self.assert_invalid_combined_filter(
                    {
                        "club": value,
                        "city": "Liverpool",
                        "league": self.club.league_id,
                    },
                    "club",
                )

    def test_combined_invalid_city_filter(self):
        for value in ("   ", "\t", "A" * 101):
            with self.subTest(value=value):
                self.assert_invalid_combined_filter(
                    {
                        "club": self.club.pk,
                        "city": value,
                        "league": self.club.league_id,
                    },
                    "city",
                )

    def test_combined_invalid_league_filter(self):
        for value in (
            "0",
            "-1",
            "invalid",
            "1.5",
            "false",
            "9223372036854775808",
        ):
            with self.subTest(value=value):
                self.assert_invalid_combined_filter(
                    {
                        "club": self.club.pk,
                        "city": "Liverpool",
                        "league": value,
                    },
                    "league",
                )

    def test_combined_empty_filters_are_ignored(self):
        scenarios = [
            (
                {
                    "club": "",
                    "city": "Liverpool",
                    "league": "",
                },
                [self.stadium.pk],
            ),
            (
                {
                    "club": self.club.pk,
                    "city": "",
                    "league": "",
                },
                [self.stadium.pk],
            ),
            (
                {
                    "club": "",
                    "city": "",
                    "league": self.spanish_league.pk,
                },
                [self.spanish_stadium.pk],
            ),
            (
                {
                    "club": "",
                    "city": "London",
                    "league": self.club.league_id,
                },
                [
                    self.other_stadium.pk,
                    self.third_stadium.pk,
                ],
            ),
        ]

        for params, expected_ids in scenarios:
            with self.subTest(params=params):
                self.assert_filtered_stadiums(
                    params,
                    expected_ids,
                )

    def test_all_combined_filters_empty(self):
        self.assert_filtered_stadiums(
            {
                "club": "",
                "city": "",
                "league": "",
            },
            self.all_stadium_ids(),
        )


class StadiumDetailFilteringTests(TestCase):

    def setUp(self):
        StadiumLeagueFilteringTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def matching_filters(self):
        return {
            "club": self.club.pk,
            "city": "Liverpool",
            "league": self.club.league_id,
        }

    def filtered_url(self, params, url=None):
        from urllib.parse import urlencode

        return (
            f"{url or self.detail_url}"
            f"?{urlencode(params)}"
        )

    def current_payload(self):
        return {
            "name": self.stadium.name,
            "city": self.stadium.city,
            "capacity": self.stadium.capacity,
            "opened": self.stadium.opened,
            "club": self.stadium.club_id,
        }

    def assert_matching_get(self, params):
        original = self.database_snapshot()

        response = self.client.get(
            self.filtered_url(params)
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            self.stadium,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_rejected_request(
        self,
        method,
        params,
        expected_status,
        expected_field=None,
    ):
        original = self.database_snapshot()
        url = self.filtered_url(params)

        if method == "get":
            response = self.client.get(url)

        elif method == "patch":
            response = self.client.patch(
                url,
                {"capacity": 70000},
                format="json",
            )

        elif method == "put":
            payload = self.current_payload()
            payload["capacity"] = 80000

            response = self.client.put(
                url,
                payload,
                format="json",
            )

        elif method == "delete":
            response = self.client.delete(url)

        else:
            self.fail(f"Unsupported method: {method}")

        self.assertEqual(
            response.status_code,
            expected_status,
            response.data,
        )

        if expected_field:
            self.assertIn(
                expected_field,
                response.data,
            )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_matching_update(
        self,
        method,
        params,
        changes,
    ):
        original = self.database_snapshot()
        url = self.filtered_url(params)

        expected_payload = self.current_payload()
        expected_payload.update(changes)

        if method == "patch":
            response = self.client.patch(
                url,
                changes,
                format="json",
            )
        else:
            response = self.client.put(
                url,
                expected_payload,
                format="json",
            )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.stadium.refresh_from_db()

        StadiumCRUDTests.assert_stadium_fields(
            self,
            self.stadium,
            expected_payload,
        )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            self.stadium,
        )

        expected = self.database_snapshot()

        original["stadiums"] = [
            {
                **record,
                **changes,
            }
            if record["id"] == self.stadium.pk
            else record
            for record in original["stadiums"]
        ]

        self.assertEqual(expected, original)

    def test_get_matching_club_filter(self):
        self.assert_matching_get({
            "club": self.club.pk,
        })

    def test_get_conflicting_club_filter(self):
        self.assert_rejected_request(
            "get",
            {"club": self.other_club.pk},
            404,
        )

    def test_get_matching_city_filter(self):
        self.assert_matching_get({
            "city": "  LiVeRpOoL  ",
        })

    def test_get_conflicting_city_filter(self):
        self.assert_rejected_request(
            "get",
            {"city": "London"},
            404,
        )

    def test_get_matching_league_filter(self):
        self.assert_matching_get({
            "league": self.club.league_id,
        })

    def test_get_conflicting_league_filter(self):
        self.assert_rejected_request(
            "get",
            {"league": self.spanish_league.pk},
            404,
        )

    def test_get_matching_combined_filters(self):
        self.assert_matching_get(
            self.matching_filters()
        )

    def test_get_conflicting_combined_filters(self):
        params = self.matching_filters()
        params["city"] = "London"

        self.assert_rejected_request(
            "get",
            params,
            404,
        )

    def test_get_invalid_club_filter(self):
        self.assert_rejected_request(
            "get",
            {"club": "invalid"},
            400,
            "club",
        )

    def test_get_invalid_city_filter(self):
        self.assert_rejected_request(
            "get",
            {"city": "   "},
            400,
            "city",
        )

    def test_get_invalid_league_filter(self):
        self.assert_rejected_request(
            "get",
            {"league": "-1"},
            400,
            "league",
        )

    def test_get_empty_filters(self):
        self.assert_matching_get({
            "club": "",
            "city": "",
            "league": "",
        })

    def test_patch_matching_filters(self):
        self.assert_matching_update(
            "patch",
            self.matching_filters(),
            {"capacity": 70000},
        )

    def test_patch_conflicting_filters(self):
        params = self.matching_filters()
        params["league"] = self.spanish_league.pk

        self.assert_rejected_request(
            "patch",
            params,
            404,
        )

    def test_patch_invalid_filters(self):
        scenarios = [
            ("club", "0"),
            ("city", "   "),
            ("league", "invalid"),
        ]

        for field, value in scenarios:
            with self.subTest(field=field):
                params = self.matching_filters()
                params[field] = value

                self.assert_rejected_request(
                    "patch",
                    params,
                    400,
                    field,
                )

    def test_put_matching_filters(self):
        self.assert_matching_update(
            "put",
            self.matching_filters(),
            {
                "name": "Updated Anfield",
                "capacity": 80000,
            },
        )

    def test_put_conflicting_filters(self):
        params = self.matching_filters()
        params["club"] = self.other_club.pk

        self.assert_rejected_request(
            "put",
            params,
            404,
        )

    def test_put_invalid_filters(self):
        scenarios = [
            ("club", "-1"),
            ("city", "A" * 101),
            ("league", "1.5"),
        ]

        for field, value in scenarios:
            with self.subTest(field=field):
                params = self.matching_filters()
                params[field] = value

                self.assert_rejected_request(
                    "put",
                    params,
                    400,
                    field,
                )

    def test_delete_matching_filters(self):
        original = self.database_snapshot()
        stadium_id = self.stadium.pk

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
            Stadium.objects.filter(
                pk=stadium_id
            ).exists()
        )

        original["stadiums"] = [
            record
            for record in original["stadiums"]
            if record["id"] != stadium_id
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_delete_conflicting_filters(self):
        params = self.matching_filters()
        params["city"] = "London"

        self.assert_rejected_request(
            "delete",
            params,
            404,
        )

    def test_delete_invalid_filters(self):
        scenarios = [
            ("club", "true"),
            ("city", "   "),
            ("league", "0"),
        ]

        for field, value in scenarios:
            with self.subTest(field=field):
                params = self.matching_filters()
                params[field] = value

                self.assert_rejected_request(
                    "delete",
                    params,
                    400,
                    field,
                )

    def test_post_ignores_query_filters(self):
        available_club = Club.objects.create(
            name="Available Club",
            short_name="AVL",
            city="Manchester",
            founded=1900,
            stadium_name="Available Stadium",
            league=self.club.league,
        )

        payload = {
            "name": "Available Stadium",
            "city": "Manchester",
            "capacity": 45000,
            "opened": 2000,
            "club": available_club.pk,
        }

        original = self.database_snapshot()

        response = self.client.post(
            self.filtered_url(
                {
                    "club": "invalid",
                    "city": "   ",
                    "league": "-1",
                },
                self.list_url,
            ),
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        created = Stadium.objects.get(
            pk=response.data["id"]
        )

        StadiumCRUDTests.assert_stadium_fields(
            self,
            created,
            payload,
        )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            created,
        )

        original["stadiums"].append({
            "id": created.pk,
            "name": payload["name"],
            "city": payload["city"],
            "capacity": payload["capacity"],
            "opened": payload["opened"],
            "club_id": available_club.pk,
        })

        original["stadiums"].sort(
            key=lambda record: record["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )


class StadiumModelRelationshipTests(TestCase):

    def setUp(self):
        StadiumLeagueFilteringTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def test_stadium_forward_club_relationship(self):
        self.assertEqual(
            self.stadium.club,
            self.club,
        )

        self.assertEqual(
            self.stadium.club_id,
            self.club.pk,
        )

    def test_club_reverse_stadium_relationship(self):
        club = Club.objects.get(pk=self.club.pk)

        self.assertEqual(
            club.stadium,
            self.stadium,
        )

    def test_stadium_club_relationship_is_one_to_one(self):
        field = Stadium._meta.get_field("club")

        self.assertTrue(field.one_to_one)
        self.assertTrue(field.unique)

    def test_stadium_club_relationship_is_required(self):
        field = Stadium._meta.get_field("club")

        self.assertFalse(field.null)
        self.assertFalse(field.blank)

    def test_stadium_club_relationship_uses_cascade(self):
        from django.db import models

        field = Stadium._meta.get_field("club")

        self.assertIs(
            field.remote_field.on_delete,
            models.CASCADE,
        )

    def test_stadium_reverse_relationship_name(self):
        field = Stadium._meta.get_field("club")

        self.assertEqual(
            field.remote_field.related_name,
            "stadium",
        )

    def test_club_without_stadium(self):
        club = Club.objects.get(
            pk=self.club_without_stadium.pk
        )

        self.assertFalse(
            Stadium.objects.filter(
                club=club
            ).exists()
        )

        with self.assertRaises(Stadium.DoesNotExist):
            _ = club.stadium

    def test_stadium_relationship_persists_after_reload(self):
        stadium = Stadium.objects.get(
            pk=self.stadium.pk
        )

        club = Club.objects.get(
            pk=self.club.pk
        )

        self.assertEqual(stadium.club, club)
        self.assertEqual(club.stadium, stadium)

    def test_stadium_indirect_league_relationship(self):
        self.assertEqual(
            self.stadium.club.league_id,
            self.club.league_id,
        )

        self.assertEqual(
            self.spanish_stadium.club.league_id,
            self.spanish_league.pk,
        )

    def test_stadium_relationships_are_independent(self):
        original = self.database_snapshot()

        self.assertNotEqual(
            self.stadium.club_id,
            self.other_stadium.club_id,
        )

        self.assertEqual(
            self.stadium.club.stadium,
            self.stadium,
        )

        self.assertEqual(
            self.other_stadium.club.stadium,
            self.other_stadium,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_club_name_change_preserves_stadium(self):
        original = self.database_snapshot()

        self.club.name = "Renamed Football Club"
        self.club.save(update_fields=["name"])

        self.stadium.refresh_from_db()

        self.assertEqual(
            self.stadium.club_id,
            self.club.pk,
        )

        self.assertEqual(
            self.stadium.club.name,
            "Renamed Football Club",
        )

        for record in original["clubs"]:
            if record["id"] == self.club.pk:
                record["name"] = "Renamed Football Club"

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_stadium_name_change_preserves_club_attributes(self):
        original = self.database_snapshot()

        self.stadium.name = "Renamed Stadium"
        self.stadium.save(update_fields=["name"])

        self.club.refresh_from_db()

        for record in original["stadiums"]:
            if record["id"] == self.stadium.pk:
                record["name"] = "Renamed Stadium"

        self.assertEqual(
            self.database_snapshot(),
            original,
        )


class StadiumReassignmentTests(TestCase):

    def setUp(self):
        StadiumLeagueFilteringTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def current_payload(self):
        self.stadium.refresh_from_db()

        return {
            "name": self.stadium.name,
            "city": self.stadium.city,
            "capacity": self.stadium.capacity,
            "opened": self.stadium.opened,
            "club": self.stadium.club_id,
        }

    def reassign_stadium(
        self,
        destination,
        method="patch",
    ):
        original = self.database_snapshot()
        stadium_id = self.stadium.pk
        payload = self.current_payload()

        payload["club"] = destination.pk

        if method == "patch":
            response = self.client.patch(
                self.detail_url,
                {"club": destination.pk},
                format="json",
            )
        else:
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

        self.stadium.refresh_from_db()

        self.assertEqual(
            self.stadium.pk,
            stadium_id,
        )

        StadiumCRUDTests.assert_stadium_fields(
            self,
            self.stadium,
            payload,
        )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            self.stadium,
        )

        for record in original["stadiums"]:
            if record["id"] == stadium_id:
                record["club_id"] = destination.pk

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        return response

    def test_patch_stadium_reassignment(self):
        self.reassign_stadium(
            self.club_without_stadium,
            "patch",
        )

        self.assertEqual(
            self.stadium.club_id,
            self.club_without_stadium.pk,
        )

    def test_put_stadium_reassignment(self):
        self.reassign_stadium(
            self.club_without_stadium,
            "put",
        )

        self.assertEqual(
            self.stadium.club_id,
            self.club_without_stadium.pk,
        )

    def test_reassignment_preserves_stadium_id(self):
        original_id = self.stadium.pk

        response = self.reassign_stadium(
            self.club_without_stadium
        )

        self.assertEqual(
            response.data["id"],
            original_id,
        )

        self.assertTrue(
            Stadium.objects.filter(
                pk=original_id,
                club=self.club_without_stadium,
            ).exists()
        )

    def test_reassignment_preserves_stadium_attributes(self):
        original = self.current_payload()

        self.reassign_stadium(
            self.club_without_stadium
        )

        updated = self.current_payload()

        original.pop("club")
        updated.pop("club")

        self.assertEqual(updated, original)

    def test_previous_club_loses_reverse_relationship(self):
        self.reassign_stadium(
            self.club_without_stadium
        )

        previous_club = Club.objects.get(
            pk=self.club.pk
        )

        self.assertFalse(
            Stadium.objects.filter(
                club=previous_club
            ).exists()
        )

        with self.assertRaises(Stadium.DoesNotExist):
            _ = previous_club.stadium

    def test_destination_club_gains_reverse_relationship(self):
        self.reassign_stadium(
            self.club_without_stadium
        )

        destination = Club.objects.get(
            pk=self.club_without_stadium.pk
        )

        self.assertEqual(
            destination.stadium,
            self.stadium,
        )

    def test_reassignment_across_leagues_updates_filtering(self):
        previous_league_id = self.club.league_id
        destination = self.club_without_stadium

        self.assertNotEqual(
            previous_league_id,
            destination.league_id,
        )

        self.reassign_stadium(destination)

        previous_response = self.client.get(
            self.list_url,
            {"league": previous_league_id},
        )

        destination_response = self.client.get(
            self.list_url,
            {"league": destination.league_id},
        )

        self.assertEqual(
            previous_response.status_code,
            200,
        )

        self.assertEqual(
            destination_response.status_code,
            200,
        )

        previous_ids = [
            record["id"]
            for record in previous_response.data
        ]

        destination_ids = [
            record["id"]
            for record in destination_response.data
        ]

        self.assertNotIn(
            self.stadium.pk,
            previous_ids,
        )

        self.assertIn(
            self.stadium.pk,
            destination_ids,
        )

    def test_reassignment_to_occupied_club_rejected(self):
        original = self.database_snapshot()

        response = self.client.patch(
            self.detail_url,
            {
                "club": self.other_stadium.club_id,
                "capacity": 90000,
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

    def test_reassignment_to_nonexistent_club_rejected(self):
        original = self.database_snapshot()

        response = self.client.patch(
            self.detail_url,
            {
                "club": self.missing_club_id,
                "name": "Invalid Reassignment",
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

    def test_reassignment_back_to_original_club(self):
        original = self.database_snapshot()

        self.reassign_stadium(
            self.club_without_stadium
        )

        self.reassign_stadium(self.club)

        original_club = Club.objects.get(
            pk=self.club.pk
        )

        destination = Club.objects.get(
            pk=self.club_without_stadium.pk
        )

        self.assertEqual(
            original_club.stadium,
            self.stadium,
        )

        with self.assertRaises(Stadium.DoesNotExist):
            _ = destination.stadium

        self.assertEqual(
            self.database_snapshot(),
            original,
        )


class StadiumDeletionBehaviourTests(TestCase):

    def setUp(self):
        StadiumLeagueFilteringTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def delete_stadium(self, method="api"):
        original = self.database_snapshot()
        stadium_id = self.stadium.pk

        if method == "api":
            response = self.client.delete(
                self.detail_url
            )

            self.assertEqual(
                response.status_code,
                204,
            )

        elif method == "orm":
            self.stadium.delete()

        else:
            self.fail(
                f"Unsupported method: {method}"
            )

        self.assertFalse(
            Stadium.objects.filter(
                pk=stadium_id
            ).exists()
        )

        original["stadiums"] = [
            record
            for record in original["stadiums"]
            if record["id"] != stadium_id
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        return stadium_id

    def test_api_stadium_deletion(self):
        stadium_id = self.delete_stadium()

        self.assertFalse(
            Stadium.objects.filter(
                pk=stadium_id
            ).exists()
        )

    def test_orm_stadium_deletion(self):
        stadium_id = self.delete_stadium(
            method="orm"
        )

        self.assertFalse(
            Stadium.objects.filter(
                pk=stadium_id
            ).exists()
        )

    def test_stadium_deletion_preserves_club(self):
        original = self.database_snapshot()

        self.delete_stadium()

        self.assertTrue(
            Club.objects.filter(
                pk=self.club.pk
            ).exists()
        )

        self.assertEqual(
            self.database_snapshot()["clubs"],
            original["clubs"],
        )

    def test_stadium_deletion_preserves_league(self):
        original = self.database_snapshot()
        league_id = self.club.league_id

        self.delete_stadium()

        self.assertTrue(
            League.objects.filter(
                pk=league_id
            ).exists()
        )

        self.assertEqual(
            self.database_snapshot()["leagues"],
            original["leagues"],
        )

    def test_deletion_preserves_unrelated_stadiums(self):
        original = self.stadium_snapshot()
        stadium_id = self.stadium.pk

        self.delete_stadium()

        expected = [
            record
            for record in original
            if record["id"] != stadium_id
        ]

        self.assertEqual(
            self.stadium_snapshot(),
            expected,
        )

    def test_deletion_removes_reverse_relationship(self):
        self.delete_stadium()

        club = Club.objects.get(
            pk=self.club.pk
        )

        with self.assertRaises(Stadium.DoesNotExist):
            _ = club.stadium

    def test_retrieve_deleted_stadium(self):
        self.delete_stadium()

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

    def test_update_deleted_stadium(self):
        payload = {
            "name": self.stadium.name,
            "city": self.stadium.city,
            "capacity": 75000,
            "opened": self.stadium.opened,
            "club": self.club.pk,
        }

        self.delete_stadium()

        original = self.database_snapshot()

        for method in ("patch", "put"):
            with self.subTest(method=method):

                if method == "patch":
                    response = self.client.patch(
                        self.detail_url,
                        {"capacity": 75000},
                        format="json",
                    )

                else:
                    response = self.client.put(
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

    def test_repeated_stadium_deletion(self):
        self.delete_stadium()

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

    def test_create_replacement_stadium_after_deletion(self):
        deleted_id = self.delete_stadium()

        original = self.database_snapshot()

        payload = {
            "name": "Replacement Stadium",
            "city": "Liverpool",
            "capacity": 70000,
            "opened": 2020,
            "club": self.club.pk,
        }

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

        replacement = Stadium.objects.get(
            pk=response.data["id"]
        )

        self.assertNotEqual(
            replacement.pk,
            deleted_id,
        )

        StadiumCRUDTests.assert_stadium_fields(
            self,
            replacement,
            payload,
        )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            replacement,
        )

        club = Club.objects.get(
            pk=self.club.pk
        )

        self.assertEqual(
            club.stadium,
            replacement,
        )

        original["stadiums"].append({
            "id": replacement.pk,
            "name": payload["name"],
            "city": payload["city"],
            "capacity": payload["capacity"],
            "opened": payload["opened"],
            "club_id": self.club.pk,
        })

        original["stadiums"].sort(
            key=lambda record: record["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_deletion_after_stadium_reassignment(self):
        previous_club_id = self.club.pk
        destination_id = self.club_without_stadium.pk

        original = self.database_snapshot()

        response = self.client.patch(
            self.detail_url,
            {"club": destination_id},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.stadium.refresh_from_db()

        self.assertEqual(
            self.stadium.club_id,
            destination_id,
        )

        stadium_id = self.delete_stadium()

        for club_id in (
            previous_club_id,
            destination_id,
        ):
            club = Club.objects.get(pk=club_id)

            with self.assertRaises(
                Stadium.DoesNotExist
            ):
                _ = club.stadium

        original["stadiums"] = [
            record
            for record in original["stadiums"]
            if record["id"] != stadium_id
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_bulk_stadium_deletion_preserves_parents(self):
        original = self.database_snapshot()

        deleted_ids = [
            self.stadium.pk,
            self.other_stadium.pk,
        ]

        deleted_count, details = (
            Stadium.objects.filter(
                pk__in=deleted_ids
            ).delete()
        )

        self.assertEqual(
            deleted_count,
            2,
        )

        self.assertEqual(
            details.get(Stadium._meta.label),
            2,
        )

        self.assertFalse(
            Stadium.objects.filter(
                pk__in=deleted_ids
            ).exists()
        )

        original["stadiums"] = [
            record
            for record in original["stadiums"]
            if record["id"] not in deleted_ids
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )


class StadiumClubCascadeTests(TestCase):

    def setUp(self):
        StadiumLeagueFilteringTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def delete_club(self, club, method="api"):
        original = self.database_snapshot()
        club_id = club.pk

        stadium_ids = list(
            Stadium.objects.filter(
                club_id=club_id
            ).values_list("pk", flat=True)
        )

        if method == "api":
            response = self.client.delete(
                f"/api/clubs/{club_id}/"
            )

            self.assertEqual(
                response.status_code,
                204,
            )

        elif method == "orm":
            club.delete()

        else:
            self.fail(
                f"Unsupported method: {method}"
            )

        self.assertFalse(
            Club.objects.filter(
                pk=club_id
            ).exists()
        )

        self.assertFalse(
            Stadium.objects.filter(
                pk__in=stadium_ids
            ).exists()
        )

        original["clubs"] = [
            record
            for record in original["clubs"]
            if record["id"] != club_id
        ]

        original["stadiums"] = [
            record
            for record in original["stadiums"]
            if record["club_id"] != club_id
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        return stadium_ids

    def reassign_stadium(self):
        response = self.client.patch(
            self.detail_url,
            {"club": self.club_without_stadium.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.stadium.refresh_from_db()

        self.assertEqual(
            self.stadium.club_id,
            self.club_without_stadium.pk,
        )

    def test_api_club_deletion_cascades_to_stadium(self):
        stadium_id = self.stadium.pk

        deleted_ids = self.delete_club(
            self.club
        )

        self.assertEqual(
            deleted_ids,
            [stadium_id],
        )

    def test_orm_club_deletion_cascades_to_stadium(self):
        stadium_id = self.stadium.pk

        deleted_ids = self.delete_club(
            self.club,
            method="orm",
        )

        self.assertEqual(
            deleted_ids,
            [stadium_id],
        )

    def test_club_deletion_preserves_league(self):
        original = self.database_snapshot()
        league_id = self.club.league_id

        self.delete_club(self.club)

        self.assertTrue(
            League.objects.filter(
                pk=league_id
            ).exists()
        )

        self.assertEqual(
            self.database_snapshot()["leagues"],
            original["leagues"],
        )

    def test_club_deletion_preserves_unrelated_stadiums(self):
        original = self.stadium_snapshot()
        club_id = self.club.pk

        self.delete_club(self.club)

        expected = [
            record
            for record in original
            if record["club_id"] != club_id
        ]

        self.assertEqual(
            self.stadium_snapshot(),
            expected,
        )

    def test_club_deletion_preserves_unrelated_clubs(self):
        original = self.database_snapshot()
        club_id = self.club.pk

        self.delete_club(self.club)

        expected = [
            record
            for record in original["clubs"]
            if record["id"] != club_id
        ]

        self.assertEqual(
            self.database_snapshot()["clubs"],
            expected,
        )

    def test_delete_club_without_stadium(self):
        original = self.stadium_snapshot()

        deleted_ids = self.delete_club(
            self.club_without_stadium
        )

        self.assertEqual(deleted_ids, [])

        self.assertEqual(
            self.stadium_snapshot(),
            original,
        )

    def test_retrieve_cascaded_stadium(self):
        self.delete_club(self.club)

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

    def test_update_cascaded_stadium(self):
        payload = {
            "name": self.stadium.name,
            "city": self.stadium.city,
            "capacity": 80000,
            "opened": self.stadium.opened,
            "club": self.club_without_stadium.pk,
        }

        self.delete_club(self.club)

        original = self.database_snapshot()

        for method in ("patch", "put"):
            with self.subTest(method=method):

                if method == "patch":
                    response = self.client.patch(
                        self.detail_url,
                        {"capacity": 80000},
                        format="json",
                    )

                else:
                    response = self.client.put(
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

    def test_delete_cascaded_stadium(self):
        self.delete_club(self.club)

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

    def test_delete_previous_club_after_reassignment(self):
        stadium_id = self.stadium.pk

        self.reassign_stadium()

        deleted_ids = self.delete_club(
            self.club
        )

        self.assertEqual(deleted_ids, [])

        self.assertTrue(
            Stadium.objects.filter(
                pk=stadium_id,
                club=self.club_without_stadium,
            ).exists()
        )

        destination = Club.objects.get(
            pk=self.club_without_stadium.pk
        )

        self.assertEqual(
            destination.stadium.pk,
            stadium_id,
        )

    def test_delete_destination_club_after_reassignment(self):
        stadium_id = self.stadium.pk
        previous_club_id = self.club.pk

        self.reassign_stadium()

        deleted_ids = self.delete_club(
            self.club_without_stadium
        )

        self.assertEqual(
            deleted_ids,
            [stadium_id],
        )

        self.assertFalse(
            Stadium.objects.filter(
                pk=stadium_id
            ).exists()
        )

        previous_club = Club.objects.get(
            pk=previous_club_id
        )

        with self.assertRaises(Stadium.DoesNotExist):
            _ = previous_club.stadium

    def test_bulk_club_deletion_cascades_to_stadiums(self):
        original = self.database_snapshot()

        club_ids = [
            self.club.pk,
            self.other_stadium.club_id,
        ]

        stadium_ids = list(
            Stadium.objects.filter(
                club_id__in=club_ids
            ).values_list("pk", flat=True)
        )

        self.assertEqual(
            len(stadium_ids),
            2,
        )

        _, details = Club.objects.filter(
            pk__in=club_ids
        ).delete()

        self.assertEqual(
            details.get(Club._meta.label),
            2,
        )

        self.assertEqual(
            details.get(Stadium._meta.label),
            2,
        )

        self.assertFalse(
            Club.objects.filter(
                pk__in=club_ids
            ).exists()
        )

        self.assertFalse(
            Stadium.objects.filter(
                pk__in=stadium_ids
            ).exists()
        )

        original["clubs"] = [
            record
            for record in original["clubs"]
            if record["id"] not in club_ids
        ]

        original["stadiums"] = [
            record
            for record in original["stadiums"]
            if record["club_id"] not in club_ids
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )


class StadiumLeagueCascadeTests(TestCase):

    def setUp(self):
        StadiumLeagueFilteringTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def delete_league(self, league, method="api"):
        original = self.database_snapshot()
        league_id = league.pk

        club_ids = list(
            Club.objects.filter(
                league_id=league_id
            ).values_list("pk", flat=True)
        )

        stadium_ids = list(
            Stadium.objects.filter(
                club_id__in=club_ids
            ).values_list("pk", flat=True)
        )

        if method == "api":
            response = self.client.delete(
                f"/api/leagues/{league_id}/"
            )

            self.assertEqual(
                response.status_code,
                204,
            )

        elif method == "orm":
            league.delete()

        else:
            self.fail(
                f"Unsupported method: {method}"
            )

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
            Stadium.objects.filter(
                pk__in=stadium_ids
            ).exists()
        )

        original["leagues"] = [
            record
            for record in original["leagues"]
            if record["id"] != league_id
        ]

        original["clubs"] = [
            record
            for record in original["clubs"]
            if record["id"] not in club_ids
        ]

        original["stadiums"] = [
            record
            for record in original["stadiums"]
            if record["club_id"] not in club_ids
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        return stadium_ids

    def reassign_stadium(self):
        response = self.client.patch(
            self.detail_url,
            {"club": self.club_without_stadium.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.stadium.refresh_from_db()

        self.assertEqual(
            self.stadium.club_id,
            self.club_without_stadium.pk,
        )

    def test_api_league_deletion_cascades_to_stadiums(self):
        stadium_id = self.stadium.pk

        deleted_ids = self.delete_league(
            self.club.league
        )

        self.assertIn(
            stadium_id,
            deleted_ids,
        )

    def test_orm_league_deletion_cascades_to_stadiums(self):
        stadium_id = self.stadium.pk

        deleted_ids = self.delete_league(
            self.club.league,
            method="orm",
        )

        self.assertIn(
            stadium_id,
            deleted_ids,
        )

    def test_league_deletion_removes_multiple_stadiums(self):
        expected_ids = [
            self.stadium.pk,
            self.other_stadium.pk,
            self.third_stadium.pk,
        ]

        deleted_ids = self.delete_league(
            self.club.league
        )

        self.assertCountEqual(
            deleted_ids,
            expected_ids,
        )

    def test_league_deletion_preserves_unrelated_leagues(self):
        original = self.database_snapshot()
        league_id = self.club.league_id

        self.delete_league(
            self.club.league
        )

        expected = [
            record
            for record in original["leagues"]
            if record["id"] != league_id
        ]

        self.assertEqual(
            self.database_snapshot()["leagues"],
            expected,
        )

    def test_league_deletion_preserves_unrelated_clubs(self):
        original = self.database_snapshot()
        league_id = self.club.league_id

        self.delete_league(
            self.club.league
        )

        expected = [
            record
            for record in original["clubs"]
            if record["league_id"] != league_id
        ]

        self.assertEqual(
            self.database_snapshot()["clubs"],
            expected,
        )

    def test_league_deletion_preserves_unrelated_stadiums(self):
        original = self.stadium_snapshot()

        deleted_ids = self.delete_league(
            self.club.league
        )

        expected = [
            record
            for record in original
            if record["id"] not in deleted_ids
        ]

        self.assertEqual(
            self.stadium_snapshot(),
            expected,
        )

        self.assertTrue(
            Stadium.objects.filter(
                pk=self.spanish_stadium.pk
            ).exists()
        )

    def test_delete_league_without_clubs(self):
        original = self.database_snapshot()

        self.assertFalse(
            Club.objects.filter(
                league=self.empty_league
            ).exists()
        )

        deleted_ids = self.delete_league(
            self.empty_league
        )

        self.assertEqual(deleted_ids, [])

        self.assertEqual(
            self.database_snapshot()["stadiums"],
            original["stadiums"],
        )

        self.assertEqual(
            self.database_snapshot()["clubs"],
            original["clubs"],
        )

    def test_delete_league_without_stadiums(self):
        original = self.stadium_snapshot()

        league = self.club_without_stadium.league
        club_id = self.club_without_stadium.pk

        self.assertFalse(
            Stadium.objects.filter(
                club__league=league
            ).exists()
        )

        deleted_ids = self.delete_league(
            league
        )

        self.assertEqual(deleted_ids, [])

        self.assertFalse(
            Club.objects.filter(
                pk=club_id
            ).exists()
        )

        self.assertEqual(
            self.stadium_snapshot(),
            original,
        )

    def test_retrieve_stadium_after_league_deletion(self):
        self.delete_league(
            self.club.league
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

    def test_mutate_stadium_after_league_deletion(self):
        payload = {
            "name": self.stadium.name,
            "city": self.stadium.city,
            "capacity": 80000,
            "opened": self.stadium.opened,
            "club": self.club_without_stadium.pk,
        }

        self.delete_league(
            self.club.league
        )

        original = self.database_snapshot()

        for method in ("patch", "put", "delete"):
            with self.subTest(method=method):

                if method == "patch":
                    response = self.client.patch(
                        self.detail_url,
                        {"capacity": 80000},
                        format="json",
                    )

                elif method == "put":
                    response = self.client.put(
                        self.detail_url,
                        payload,
                        format="json",
                    )

                else:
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

    def test_delete_previous_league_after_reassignment(self):
        previous_league = self.club.league
        stadium_id = self.stadium.pk

        self.assertNotEqual(
            previous_league.pk,
            self.club_without_stadium.league_id,
        )

        self.reassign_stadium()

        deleted_ids = self.delete_league(
            previous_league
        )

        self.assertNotIn(
            stadium_id,
            deleted_ids,
        )

        self.assertTrue(
            Stadium.objects.filter(
                pk=stadium_id,
                club=self.club_without_stadium,
            ).exists()
        )

        destination = Club.objects.get(
            pk=self.club_without_stadium.pk
        )

        self.assertEqual(
            destination.stadium.pk,
            stadium_id,
        )

        response = self.client.get(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_delete_destination_league_after_reassignment(self):
        stadium_id = self.stadium.pk
        previous_club_id = self.club.pk
        previous_league_id = self.club.league_id

        self.reassign_stadium()

        deleted_ids = self.delete_league(
            self.club_without_stadium.league
        )

        self.assertIn(
            stadium_id,
            deleted_ids,
        )

        self.assertFalse(
            Stadium.objects.filter(
                pk=stadium_id
            ).exists()
        )

        self.assertTrue(
            League.objects.filter(
                pk=previous_league_id
            ).exists()
        )

        previous_club = Club.objects.get(
            pk=previous_club_id
        )

        with self.assertRaises(Stadium.DoesNotExist):
            _ = previous_club.stadium

        response = self.client.get(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            404,
        )


class StadiumCrossApplicationTests(TestCase):

    def setUp(self):
        from datetime import date, timedelta
        from django.utils import timezone
        from players.models import Player
        from managers.models import Manager
        from competitions.models import (
            Competition,
            Season,
            CompetitionEntry,
            KnockoutRound,
            KnockoutTie,
        )
        from fixtures.models import Match

        StadiumLeagueFilteringTests.setUp(self)

        for club in (
            self.club,
            self.occupied_club,
            self.club_without_stadium,
        ):
            Player.objects.create(
                first_name="Test",
                last_name="Player",
                nationality="English",
                date_of_birth=date(2000, 1, 1),
                position="MID",
                shirt_number=10,
                club=club,
            )

            Manager.objects.create(
                first_name="Test",
                last_name="Manager",
                nationality="English",
                date_of_birth=date(1980, 1, 1),
                appointed_date=date(2024, 7, 1),
                club=club,
            )

        self.competition = Competition.objects.create(
            name="Cross Application Cup",
            country="England",
            competition_type="DOMESTIC_CUP",
        )

        self.season = Season.objects.create(
            competition=self.competition,
            name="2026/27",
            start_date=date(2026, 7, 1),
            end_date=date(2027, 6, 30),
            is_current=True,
        )

        for club in (
            self.club,
            self.occupied_club,
        ):
            CompetitionEntry.objects.create(
                season=self.season,
                club=club,
            )

        self.knockout_round = KnockoutRound.objects.create(
            season=self.season,
            name="FINAL",
            order=1,
            tie_format="SINGLE_LEG",
        )

        self.knockout_tie = KnockoutTie.objects.create(
            knockout_round=self.knockout_round,
            home_club=self.club,
            away_club=self.occupied_club,
        )

        self.match = Match.objects.create(
            home_club=self.club,
            away_club=self.occupied_club,
            season=self.season,
            knockout_tie=self.knockout_tie,
            leg=1,
            kickoff=timezone.now() + timedelta(days=7),
            status="SCHEDULED",
        )

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def cross_application_snapshot(self):
        from players.models import Player
        from managers.models import Manager
        from competitions.models import (
            Competition,
            Season,
            CompetitionEntry,
            CompetitionGroup,
            KnockoutRound,
            KnockoutTie,
        )
        from fixtures.models import Match

        models = (
            League,
            Club,
            Player,
            Manager,
            Competition,
            Season,
            CompetitionEntry,
            CompetitionGroup,
            KnockoutRound,
            KnockoutTie,
            Match,
        )

        return {
            model._meta.label: list(
                model.objects.order_by("pk").values()
            )
            for model in models
        }

    def full_snapshot(self):
        return {
            "stadiums": self.stadium_snapshot(),
            "applications": self.cross_application_snapshot(),
        }

    def stadium_payload(self, **changes):
        payload = {
            "name": self.stadium.name,
            "city": self.stadium.city,
            "capacity": self.stadium.capacity,
            "opened": self.stadium.opened,
            "club": self.stadium.club_id,
        }

        payload.update(changes)

        return payload

    def test_create_preserves_cross_application_data(self):
        original = self.cross_application_snapshot()
        stadiums = self.stadium_snapshot()

        payload = self.stadium_payload(
            name="New Stadium",
            city="Milan",
            capacity=75000,
            opened=2000,
            club=self.club_without_stadium.pk,
        )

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

        created = Stadium.objects.get(
            pk=response.data["id"]
        )

        StadiumCRUDTests.assert_stadium_fields(
            self,
            created,
            payload,
        )

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            created,
        )

        self.assertEqual(
            list(
                Stadium.objects.exclude(
                    pk=created.pk
                ).order_by("pk").values()
            ),
            stadiums,
        )

        self.assertEqual(
            self.cross_application_snapshot(),
            original,
        )

    def assert_successful_update(
        self,
        method,
        payload,
    ):
        original = self.cross_application_snapshot()
        expected = self.stadium_snapshot()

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

        self.stadium.refresh_from_db()

        for field, value in payload.items():
            model_field = (
                "club_id" if field == "club"
                else field
            )

            self.assertEqual(
                getattr(self.stadium, model_field),
                value,
            )

            for record in expected:
                if record["id"] == self.stadium.pk:
                    record[model_field] = value

        StadiumCRUDTests.assert_response_fields(
            self,
            response.data,
            self.stadium,
        )

        self.assertEqual(
            self.stadium_snapshot(),
            expected,
        )

        self.assertEqual(
            self.cross_application_snapshot(),
            original,
        )

    def test_patch_preserves_cross_application_data(self):
        self.assert_successful_update(
            "patch",
            {"capacity": 80000},
        )

    def test_put_preserves_cross_application_data(self):
        self.assert_successful_update(
            "put",
            self.stadium_payload(
                name="Updated Stadium",
                city="Liverpool",
                capacity=85000,
                opened=2005,
            ),
        )

    def test_reassignment_preserves_cross_application_data(self):
        self.assert_successful_update(
            "patch",
            {"club": self.club_without_stadium.pk},
        )

        destination = Club.objects.get(
            pk=self.club_without_stadium.pk
        )

        self.assertEqual(
            destination.stadium.pk,
            self.stadium.pk,
        )

        previous = Club.objects.get(
            pk=self.club.pk
        )

        with self.assertRaises(Stadium.DoesNotExist):
            _ = previous.stadium

    def test_delete_preserves_cross_application_data(self):
        original = self.cross_application_snapshot()
        stadium_id = self.stadium.pk

        expected = [
            record
            for record in self.stadium_snapshot()
            if record["id"] != stadium_id
        ]

        response = self.client.delete(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            204,
        )

        self.assertEqual(
            self.stadium_snapshot(),
            expected,
        )

        self.assertEqual(
            self.cross_application_snapshot(),
            original,
        )

    def test_bulk_delete_preserves_cross_application_data(self):
        original = self.cross_application_snapshot()

        deleted_ids = [
            self.stadium.pk,
            self.other_stadium.pk,
        ]

        expected = [
            record
            for record in self.stadium_snapshot()
            if record["id"] not in deleted_ids
        ]

        deleted_count, details = (
            Stadium.objects.filter(
                pk__in=deleted_ids
            ).delete()
        )

        self.assertEqual(deleted_count, 2)

        self.assertEqual(
            details.get(Stadium._meta.label),
            2,
        )

        self.assertEqual(
            self.stadium_snapshot(),
            expected,
        )

        self.assertEqual(
            self.cross_application_snapshot(),
            original,
        )

    def test_invalid_reassignment_preserves_all_data(self):
        original = self.full_snapshot()

        response = self.client.patch(
            self.detail_url,
            {
                "club": self.occupied_club.pk,
                "capacity": 90000,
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
            self.full_snapshot(),
            original,
        )

    def test_invalid_attributes_preserve_all_data(self):
        original = self.full_snapshot()

        response = self.client.patch(
            self.detail_url,
            {
                "name": "Updated Stadium",
                "capacity": 0,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )

        self.assertIn("capacity", response.data)

        self.assertEqual(
            self.full_snapshot(),
            original,
        )

    def assert_protected_orm_deletion(self, instance):
        from django.db.models.deletion import ProtectedError

        original = self.full_snapshot()

        with self.assertRaises(ProtectedError):
            instance.delete()

        self.assertEqual(
            self.full_snapshot(),
            original,
        )

    def test_protected_home_club_orm_deletion(self):
        self.assert_protected_orm_deletion(
            self.club
        )

    def test_protected_away_club_orm_deletion(self):
        self.assert_protected_orm_deletion(
            self.occupied_club
        )

    def assert_protected_api_deletion(self, url):

        original = self.full_snapshot()

        client = staff_api_client(user=self.staff_user, raise_request_exception=False)

        response = client.delete(url)

        print(
            f"Protected deletion diagnostic: "
            f"{url} -> HTTP {response.status_code}"
        )

        self.assertIn(
            response.status_code,
            (400, 409, 500),
        )

        self.assertEqual(
            self.full_snapshot(),
            original,
        )

    def test_protected_club_api_deletion(self):
        self.assert_protected_api_deletion(
            f"/api/clubs/{self.club.pk}/"
        )

    def test_protected_league_api_deletion(self):
        self.assert_protected_api_deletion(
            f"/api/leagues/{self.club.league_id}/"
        )


class StadiumDatabaseConstraintTests(TestCase):

    def setUp(self):
        StadiumClubValidationTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def valid_stadium_data(self, **changes):
        data = {
            "name": "Database Test Stadium",
            "city": "London",
            "capacity": 60000,
            "opened": 2006,
            "club_id": self.other_club.pk,
        }

        data.update(changes)

        return data

    def assert_rejected_write(
        self,
        operation,
        expected_exception=None,
        constraint_name=None,
    ):
        from django.db import (
            connection,
            transaction,
            IntegrityError,
        )

        if expected_exception is None:
            expected_exception = IntegrityError

        original = self.database_snapshot()

        with self.assertRaises(expected_exception) as error:
            with transaction.atomic():

                operation()

                with connection.cursor() as cursor:
                    cursor.execute(
                        "SET CONSTRAINTS ALL IMMEDIATE"
                    )

        if constraint_name is not None:
            diagnostic = getattr(
                error.exception.__cause__,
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

    def assert_successful_creation(self, **changes):
        original = self.database_snapshot()

        data = self.valid_stadium_data(**changes)

        created = Stadium.objects.create(**data)

        created.refresh_from_db()

        for field, value in data.items():
            self.assertEqual(
                getattr(created, field),
                value,
            )

        original["stadiums"].append(
            Stadium.objects.filter(
                pk=created.pk
            ).values().get()
        )

        original["stadiums"].sort(
            key=lambda record: record["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        club = Club.objects.get(
            pk=created.club_id
        )

        self.assertEqual(
            club.stadium.pk,
            created.pk,
        )

        return created

    def test_valid_direct_orm_creation(self):
        self.assert_successful_creation()

    def test_duplicate_primary_key_rejected(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.create(
                **self.valid_stadium_data(
                    id=self.stadium.pk
                )
            ),
            constraint_name="stadiums_stadium_pkey",
        )

    def test_duplicate_club_assignment_rejected(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.create(
                **self.valid_stadium_data(
                    club_id=self.club.pk
                )
            ),
            constraint_name=(
                "stadiums_stadium_club_id_key"
            ),
        )

    def test_reassignment_to_occupied_club_rejected(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.filter(
                pk=self.stadium.pk
            ).update(
                club_id=self.occupied_club.pk
            ),
            constraint_name=(
                "stadiums_stadium_club_id_key"
            ),
        )

    def test_nonexistent_club_rejected(self):
        missing_id = (
            Club.objects.order_by("-pk")
            .values_list("pk", flat=True)
            .first() + 1000
        )

        self.assertFalse(
            Club.objects.filter(
                pk=missing_id
            ).exists()
        )

        self.assert_rejected_write(
            lambda: Stadium.objects.create(
                **self.valid_stadium_data(
                    club_id=missing_id
                )
            ),
            constraint_name=(
                "stadiums_stadium_club_id_"
                "06d7f87b_fk_clubs_club_id"
            ),
        )

    def test_null_club_rejected(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.create(
                **self.valid_stadium_data(
                    club_id=None
                )
            )
        )

    def test_null_name_rejected(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.create(
                **self.valid_stadium_data(
                    name=None
                )
            )
        )

    def test_null_city_rejected(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.create(
                **self.valid_stadium_data(
                    city=None
                )
            )
        )

    def test_null_capacity_rejected(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.create(
                **self.valid_stadium_data(
                    capacity=None
                )
            )
        )

    def test_name_exceeding_database_length_rejected(self):
        from django.db import DataError

        max_length = Stadium._meta.get_field(
            "name"
        ).max_length

        self.assert_rejected_write(
            lambda: Stadium.objects.create(
                **self.valid_stadium_data(
                    name="A" * (max_length + 1)
                )
            ),
            expected_exception=DataError,
        )

    def test_city_exceeding_database_length_rejected(self):
        from django.db import DataError

        max_length = Stadium._meta.get_field(
            "city"
        ).max_length

        self.assert_rejected_write(
            lambda: Stadium.objects.create(
                **self.valid_stadium_data(
                    city="A" * (max_length + 1)
                )
            ),
            expected_exception=DataError,
        )

    def test_negative_capacity_rejected(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.create(
                **self.valid_stadium_data(
                    capacity=-1
                )
            ),
            constraint_name=(
                "stadiums_stadium_capacity_check"
            ),
        )

    def test_negative_opening_year_rejected(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.create(
                **self.valid_stadium_data(
                    opened=-1
                )
            ),
            constraint_name=(
                "stadiums_stadium_opened_check"
            ),
        )

    def test_capacity_exceeding_integer_range_rejected(self):
        from django.db import DataError

        self.assert_rejected_write(
            lambda: Stadium.objects.create(
                **self.valid_stadium_data(
                    capacity=2147483648
                )
            ),
            expected_exception=DataError,
        )

    def test_opening_year_exceeding_integer_range_rejected(self):
        from django.db import DataError

        self.assert_rejected_write(
            lambda: Stadium.objects.create(
                **self.valid_stadium_data(
                    opened=2147483648
                )
            ),
            expected_exception=DataError,
        )

    def test_null_opening_year_accepted(self):
        self.assert_successful_creation(
            opened=None
        )

    def test_maximum_supported_capacity_accepted(self):
        self.assert_successful_creation(
            capacity=2147483647
        )

    def test_replacement_stadium_after_deletion(self):
        original = self.database_snapshot()

        previous_id = self.stadium.pk
        club_id = self.club.pk

        self.stadium.delete()

        replacement = Stadium.objects.create(
            **self.valid_stadium_data(
                club_id=club_id
            )
        )

        replacement.refresh_from_db()

        self.assertNotEqual(
            replacement.pk,
            previous_id,
        )

        self.assertFalse(
            Stadium.objects.filter(
                pk=previous_id
            ).exists()
        )

        original["stadiums"] = [
            record
            for record in original["stadiums"]
            if record["id"] != previous_id
        ]

        original["stadiums"].append(
            Stadium.objects.filter(
                pk=replacement.pk
            ).values().get()
        )

        original["stadiums"].sort(
            key=lambda record: record["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        club = Club.objects.get(pk=club_id)

        self.assertEqual(
            club.stadium.pk,
            replacement.pk,
        )

    def test_failed_multi_field_update_preserves_data(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.filter(
                pk=self.stadium.pk
            ).update(
                name="Invalid Updated Stadium",
                city="Updated City",
                capacity=-1,
            ),
            constraint_name=(
                "stadiums_stadium_capacity_check"
            ),
        )

    def test_failed_club_reassignment_preserves_relationship(self):
        previous_club_id = self.stadium.club_id
        stadium_id = self.stadium.pk

        self.assert_rejected_write(
            lambda: Stadium.objects.filter(
                pk=stadium_id
            ).update(
                club_id=self.occupied_club.pk,
                capacity=90000,
                name="Invalid Reassignment",
            ),
            constraint_name=(
                "stadiums_stadium_club_id_key"
            ),
        )

        self.stadium.refresh_from_db()

        self.assertEqual(
            self.stadium.club_id,
            previous_club_id,
        )

        previous_club = Club.objects.get(
            pk=previous_club_id
        )

        occupied_club = Club.objects.get(
            pk=self.occupied_club.pk
        )

        self.assertEqual(
            previous_club.stadium.pk,
            stadium_id,
        )

        self.assertEqual(
            occupied_club.stadium.pk,
            self.other_stadium.pk,
        )


class StadiumValidationConsistencyTests(TestCase):

    def setUp(self):
        from django.utils import timezone

        StadiumClubValidationTests.setUp(self)

        self.current_year = timezone.now().year

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def valid_stadium_data(self, **changes):
        return StadiumDatabaseConstraintTests.valid_stadium_data(
            self,
            **changes,
        )

    def assert_validation_behaviour(
        self,
        changes,
        model_valid,
        serializer_valid,
        error_field=None,
        orm_accepts=False,
    ):
        from django.core.exceptions import ValidationError
        from stadiums.serializers import StadiumSerializer

        original = self.database_snapshot()

        data = self.valid_stadium_data(**changes)

        instance = Stadium(**data)

        if model_valid:
            instance.full_clean()
        else:
            with self.assertRaises(ValidationError) as error:
                instance.full_clean()

            self.assertIn(
                error_field,
                error.exception.message_dict,
            )

        payload = data.copy()

        payload["club"] = payload.pop("club_id")

        serializer = StadiumSerializer(data=payload)

        self.assertEqual(
            serializer.is_valid(),
            serializer_valid,
            serializer.errors,
        )

        if not serializer_valid:
            self.assertIn(
                error_field,
                serializer.errors,
            )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        if orm_accepts:
            StadiumDatabaseConstraintTests.assert_successful_creation(
                self,
                **changes,
            )

    def assert_queryset_validation_bypass(
        self,
        field,
        value,
    ):
        from stadiums.serializers import StadiumSerializer

        original = self.database_snapshot()

        serializer = StadiumSerializer(
            instance=self.stadium,
            data={field: value},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            field,
            serializer.errors,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        updated = Stadium.objects.filter(
            pk=self.stadium.pk
        ).update(
            **{field: value}
        )

        self.assertEqual(updated, 1)

        self.stadium.refresh_from_db()

        self.assertEqual(
            getattr(self.stadium, field),
            value,
        )

        for record in original["stadiums"]:
            if record["id"] == self.stadium.pk:
                record[field] = value

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_valid_stadium_validation_consistency(self):
        self.assert_validation_behaviour(
            {},
            model_valid=True,
            serializer_valid=True,
            orm_accepts=True,
        )

    def test_empty_name_validation(self):
        self.assert_validation_behaviour(
            {"name": ""},
            model_valid=False,
            serializer_valid=False,
            error_field="name",
            orm_accepts=True,
        )

    def test_empty_city_validation(self):
        self.assert_validation_behaviour(
            {"city": ""},
            model_valid=False,
            serializer_valid=False,
            error_field="city",
            orm_accepts=True,
        )

    def test_whitespace_only_name_validation(self):
        self.assert_validation_behaviour(
            {"name": "   "},
            model_valid=True,
            serializer_valid=False,
            error_field="name",
            orm_accepts=True,
        )

    def test_whitespace_only_city_validation(self):
        self.assert_validation_behaviour(
            {"city": "   "},
            model_valid=True,
            serializer_valid=False,
            error_field="city",
            orm_accepts=True,
        )

    def test_excessive_name_length_validation(self):
        self.assert_validation_behaviour(
            {"name": "A" * 151},
            model_valid=False,
            serializer_valid=False,
            error_field="name",
        )

    def test_excessive_city_length_validation(self):
        self.assert_validation_behaviour(
            {"city": "A" * 101},
            model_valid=False,
            serializer_valid=False,
            error_field="city",
        )

    def test_zero_capacity_validation(self):
        self.assert_validation_behaviour(
            {"capacity": 0},
            model_valid=True,
            serializer_valid=False,
            error_field="capacity",
            orm_accepts=True,
        )

    def test_negative_capacity_validation(self):
        self.assert_validation_behaviour(
            {"capacity": -1},
            model_valid=False,
            serializer_valid=False,
            error_field="capacity",
        )

    def test_zero_opening_year_validation(self):
        self.assert_validation_behaviour(
            {"opened": 0},
            model_valid=True,
            serializer_valid=False,
            error_field="opened",
            orm_accepts=True,
        )

    def test_future_opening_year_validation(self):
        self.assert_validation_behaviour(
            {"opened": self.current_year + 1},
            model_valid=True,
            serializer_valid=False,
            error_field="opened",
            orm_accepts=True,
        )

    def test_null_opening_year_validation(self):
        self.assert_validation_behaviour(
            {"opened": None},
            model_valid=True,
            serializer_valid=True,
            orm_accepts=True,
        )

    def test_occupied_club_validation(self):
        self.assert_validation_behaviour(
            {"club_id": self.occupied_club.pk},
            model_valid=False,
            serializer_valid=False,
            error_field="club",
        )

    def test_nonexistent_club_validation(self):
        missing_id = (
            Club.objects.order_by("-pk")
            .values_list("pk", flat=True)
            .first() + 1000
        )

        self.assert_validation_behaviour(
            {"club_id": missing_id},
            model_valid=False,
            serializer_valid=False,
            error_field="club",
        )

    def test_queryset_update_accepts_empty_name(self):
        self.assert_queryset_validation_bypass(
            "name",
            "",
        )

    def test_queryset_update_accepts_empty_city(self):
        self.assert_queryset_validation_bypass(
            "city",
            "",
        )

    def test_queryset_update_accepts_whitespace_name(self):
        self.assert_queryset_validation_bypass(
            "name",
            "   ",
        )

    def test_queryset_update_accepts_whitespace_city(self):
        self.assert_queryset_validation_bypass(
            "city",
            "   ",
        )

    def test_queryset_update_accepts_zero_capacity(self):
        self.assert_queryset_validation_bypass(
            "capacity",
            0,
        )

    def test_queryset_update_accepts_zero_opening_year(self):
        self.assert_queryset_validation_bypass(
            "opened",
            0,
        )

    def test_queryset_update_accepts_future_opening_year(self):
        self.assert_queryset_validation_bypass(
            "opened",
            self.current_year + 1,
        )


class StadiumBulkOperationTests(TestCase):

    def setUp(self):
        from django.utils import timezone

        StadiumLeagueFilteringTests.setUp(self)

        self.current_year = timezone.now().year

        self.free_club = Club.objects.create(
            name="Borussia Dortmund",
            short_name="BVB",
            city="Dortmund",
            founded=1909,
            stadium_name="Signal Iduna Park",
            league=self.empty_league,
        )

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def build_stadium(self, club_id, **changes):
        data = {
            "name": "Bulk Test Stadium",
            "city": "Test City",
            "capacity": 60000,
            "opened": 2006,
            "club_id": club_id,
        }

        data.update(changes)

        return Stadium(**data)

    def generate_missing_club_id(self):
        return (
            Club.objects.order_by("-pk")
            .values_list("pk", flat=True)
            .first() + 1000
        )

    def assert_rejected_write(
        self,
        operation,
        expected_exception=None,
        constraint_name=None,
    ):
        return StadiumDatabaseConstraintTests.assert_rejected_write(
            self,
            operation,
            expected_exception=expected_exception,
            constraint_name=constraint_name,
        )

    def assert_bulk_creation(self, stadiums):
        original = self.database_snapshot()

        expected = [
            {
                "name": stadium.name,
                "city": stadium.city,
                "capacity": stadium.capacity,
                "opened": stadium.opened,
                "club_id": stadium.club_id,
            }
            for stadium in stadiums
        ]

        created = Stadium.objects.bulk_create(stadiums)

        self.assertEqual(
            len(created),
            len(expected),
        )

        for stadium, expected_fields in zip(
            created,
            expected,
        ):
            self.assertIsNotNone(stadium.pk)

            stadium.refresh_from_db()

            for field, value in expected_fields.items():
                self.assertEqual(
                    getattr(stadium, field),
                    value,
                )

            original["stadiums"].append(
                {
                    "id": stadium.pk,
                    **expected_fields,
                }
            )

            club = Club.objects.get(
                pk=stadium.club_id
            )

            self.assertEqual(
                club.stadium.pk,
                stadium.pk,
            )

        original["stadiums"].sort(
            key=lambda record: record["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        return created

    def assert_bulk_update(self, changes):
        original = self.database_snapshot()

        stadiums = [
            self.stadium,
            self.other_stadium,
        ]

        for stadium in stadiums:
            for field, value in changes.items():
                setattr(stadium, field, value)

        updated = Stadium.objects.bulk_update(
            stadiums,
            list(changes),
        )

        self.assertEqual(updated, 2)

        for stadium in stadiums:
            stadium.refresh_from_db()

            for field, value in changes.items():
                self.assertEqual(
                    getattr(stadium, field),
                    value,
                )

        stadium_ids = {
            stadium.pk for stadium in stadiums
        }

        for record in original["stadiums"]:
            if record["id"] in stadium_ids:
                record.update(changes)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_bulk_create_distinct_available_clubs(self):
        self.assert_bulk_creation([
            self.build_stadium(
                self.club_without_stadium.pk,
                name="First Bulk Stadium",
            ),
            self.build_stadium(
                self.free_club.pk,
                name="Second Bulk Stadium",
            ),
        ])

    def test_bulk_create_duplicate_destination_club(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.bulk_create([
                self.build_stadium(
                    self.free_club.pk,
                    name="First Stadium",
                ),
                self.build_stadium(
                    self.free_club.pk,
                    name="Second Stadium",
                ),
            ]),
            constraint_name=(
                "stadiums_stadium_club_id_key"
            ),
        )

    def test_bulk_create_occupied_club(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.bulk_create([
                self.build_stadium(
                    self.free_club.pk
                ),
                self.build_stadium(
                    self.club.pk
                ),
            ]),
            constraint_name=(
                "stadiums_stadium_club_id_key"
            ),
        )

    def test_bulk_create_nonexistent_club(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.bulk_create([
                self.build_stadium(
                    self.free_club.pk
                ),
                self.build_stadium(
                    self.generate_missing_club_id()
                ),
            ]),
            constraint_name=(
                "stadiums_stadium_club_id_"
                "06d7f87b_fk_clubs_club_id"
            ),
        )

    def test_bulk_create_null_club(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.bulk_create([
                self.build_stadium(
                    self.free_club.pk
                ),
                self.build_stadium(None),
            ])
        )

    def test_bulk_create_excessive_name_length(self):
        from django.db import DataError

        self.assert_rejected_write(
            lambda: Stadium.objects.bulk_create([
                self.build_stadium(
                    self.free_club.pk
                ),
                self.build_stadium(
                    self.club_without_stadium.pk,
                    name="A" * 151,
                ),
            ]),
            expected_exception=DataError,
        )

    def test_bulk_create_negative_capacity(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.bulk_create([
                self.build_stadium(
                    self.free_club.pk
                ),
                self.build_stadium(
                    self.club_without_stadium.pk,
                    capacity=-1,
                ),
            ]),
            constraint_name=(
                "stadiums_stadium_capacity_check"
            ),
        )

    def test_bulk_create_negative_opening_year(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.bulk_create([
                self.build_stadium(
                    self.free_club.pk
                ),
                self.build_stadium(
                    self.club_without_stadium.pk,
                    opened=-1,
                ),
            ]),
            constraint_name=(
                "stadiums_stadium_opened_check"
            ),
        )

    def test_bulk_create_accepts_empty_required_text(self):
        self.assert_bulk_creation([
            self.build_stadium(
                self.free_club.pk,
                name="",
            ),
            self.build_stadium(
                self.club_without_stadium.pk,
                city="",
            ),
        ])

    def test_bulk_create_accepts_whitespace_text(self):
        self.assert_bulk_creation([
            self.build_stadium(
                self.free_club.pk,
                name="   ",
            ),
            self.build_stadium(
                self.club_without_stadium.pk,
                city="   ",
            ),
        ])

    def test_bulk_create_accepts_zero_capacity(self):
        self.assert_bulk_creation([
            self.build_stadium(
                self.free_club.pk,
                capacity=0,
            ),
            self.build_stadium(
                self.club_without_stadium.pk,
                capacity=0,
            ),
        ])

    def test_bulk_create_accepts_invalid_opening_years(self):
        self.assert_bulk_creation([
            self.build_stadium(
                self.free_club.pk,
                opened=0,
            ),
            self.build_stadium(
                self.club_without_stadium.pk,
                opened=self.current_year + 1,
            ),
        ])

    def test_valid_bulk_update(self):
        self.assert_bulk_update({
            "capacity": 75000,
            "city": "Updated City",
        })

    def test_bulk_update_duplicate_destination_club(self):
        self.stadium.club_id = self.free_club.pk
        self.other_stadium.club_id = self.free_club.pk

        self.assert_rejected_write(
            lambda: Stadium.objects.bulk_update(
                [
                    self.stadium,
                    self.other_stadium,
                ],
                ["club"],
            ),
            constraint_name=(
                "stadiums_stadium_club_id_key"
            ),
        )

    def test_bulk_update_nonexistent_club(self):
        self.stadium.club_id = self.generate_missing_club_id()
        self.other_stadium.club_id = self.free_club.pk

        self.assert_rejected_write(
            lambda: Stadium.objects.bulk_update(
                [
                    self.stadium,
                    self.other_stadium,
                ],
                ["club"],
            ),
            constraint_name=(
                "stadiums_stadium_club_id_"
                "06d7f87b_fk_clubs_club_id"
            ),
        )

    def test_bulk_update_negative_capacity(self):
        self.stadium.capacity = 80000
        self.other_stadium.capacity = -1

        self.assert_rejected_write(
            lambda: Stadium.objects.bulk_update(
                [
                    self.stadium,
                    self.other_stadium,
                ],
                ["capacity"],
            ),
            constraint_name=(
                "stadiums_stadium_capacity_check"
            ),
        )

    def test_bulk_update_accepts_zero_capacity(self):
        self.assert_bulk_update({
            "capacity": 0,
        })

    def test_bulk_update_accepts_future_opening_year(self):
        self.assert_bulk_update({
            "opened": self.current_year + 1,
        })

    def test_bulk_update_accepts_invalid_text(self):
        self.assert_bulk_update({
            "name": "",
            "city": "   ",
        })

    def test_multi_batch_bulk_create_rolls_back(self):
        self.assert_rejected_write(
            lambda: Stadium.objects.bulk_create(
                [
                    self.build_stadium(
                        self.free_club.pk,
                        name="Valid First Batch",
                    ),
                    self.build_stadium(
                        self.club_without_stadium.pk,
                        name="Invalid Second Batch",
                        capacity=-1,
                    ),
                ],
                batch_size=1,
            ),
            constraint_name=(
                "stadiums_stadium_capacity_check"
            ),
        )


class StadiumTransactionTests(TransactionTestCase):

    def setUp(self):
        StadiumBulkOperationTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def build_stadium(self, club_id, **changes):
        return StadiumBulkOperationTests.build_stadium(
            self,
            club_id,
            **changes,
        )

    def generate_missing_club_id(self):
        return StadiumBulkOperationTests.generate_missing_club_id(
            self
        )

    def assert_created_stadium(self, original, stadium):
        stadium.refresh_from_db()

        original["stadiums"].append(
            Stadium.objects.filter(
                pk=stadium.pk
            ).values().get()
        )

        original["stadiums"].sort(
            key=lambda record: record["id"]
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        club = Club.objects.get(
            pk=stadium.club_id
        )

        self.assertEqual(
            club.stadium.pk,
            stadium.pk,
        )

    def assert_updated_stadium(self, original, **changes):
        self.stadium.refresh_from_db()

        for field, value in changes.items():
            self.assertEqual(
                getattr(self.stadium, field),
                value,
            )

        for record in original["stadiums"]:
            if record["id"] == self.stadium.pk:
                record.update(changes)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_successful_atomic_creation(self):
        from django.db import transaction, connection

        original = self.database_snapshot()

        self.assertTrue(connection.get_autocommit())

        with transaction.atomic():
            created = self.build_stadium(
                self.free_club.pk,
                name="Atomic Stadium",
            )

            created.save()

            self.assertTrue(
                Stadium.objects.filter(
                    pk=created.pk
                ).exists()
            )

        self.assertTrue(connection.get_autocommit())

        self.assert_created_stadium(
            original,
            created,
        )

    def test_atomic_creation_rollback(self):
        from django.db import transaction

        original = self.database_snapshot()

        with self.assertRaisesMessage(
            RuntimeError,
            "Forced creation rollback",
        ):
            with transaction.atomic():
                created = self.build_stadium(
                    self.free_club.pk
                )

                created.save()

                self.assertTrue(
                    Stadium.objects.filter(
                        pk=created.pk
                    ).exists()
                )

                raise RuntimeError(
                    "Forced creation rollback"
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.assertFalse(
            Stadium.objects.filter(
                club_id=self.free_club.pk
            ).exists()
        )

    def test_successful_atomic_update(self):
        from django.db import transaction

        original = self.database_snapshot()

        changes = {
            "name": "Updated Atomic Stadium",
            "capacity": 80000,
        }

        with transaction.atomic():
            updated = Stadium.objects.filter(
                pk=self.stadium.pk
            ).update(**changes)

            self.assertEqual(updated, 1)

        self.assert_updated_stadium(
            original,
            **changes,
        )

    def test_atomic_update_rollback(self):
        from django.db import transaction

        original = self.database_snapshot()

        with self.assertRaisesMessage(
            RuntimeError,
            "Forced update rollback",
        ):
            with transaction.atomic():
                updated = Stadium.objects.filter(
                    pk=self.stadium.pk
                ).update(
                    name="Temporary Stadium",
                    capacity=90000,
                )

                self.assertEqual(updated, 1)

                self.stadium.refresh_from_db()

                self.assertEqual(
                    self.stadium.capacity,
                    90000,
                )

                raise RuntimeError(
                    "Forced update rollback"
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_successful_atomic_reassignment(self):
        from django.db import transaction

        original = self.database_snapshot()

        previous_club_id = self.stadium.club_id

        with transaction.atomic():
            updated = Stadium.objects.filter(
                pk=self.stadium.pk
            ).update(
                club_id=self.free_club.pk
            )

            self.assertEqual(updated, 1)

        self.assert_updated_stadium(
            original,
            club_id=self.free_club.pk,
        )

        previous_club = Club.objects.get(
            pk=previous_club_id
        )

        destination_club = Club.objects.get(
            pk=self.free_club.pk
        )

        with self.assertRaises(Stadium.DoesNotExist):
            previous_club.stadium

        self.assertEqual(
            destination_club.stadium.pk,
            self.stadium.pk,
        )

    def test_atomic_reassignment_rollback(self):
        from django.db import transaction

        original = self.database_snapshot()

        previous_club_id = self.stadium.club_id

        with self.assertRaisesMessage(
            RuntimeError,
            "Forced reassignment rollback",
        ):
            with transaction.atomic():
                updated = Stadium.objects.filter(
                    pk=self.stadium.pk
                ).update(
                    club_id=self.free_club.pk
                )

                self.assertEqual(updated, 1)

                self.stadium.refresh_from_db()

                self.assertEqual(
                    self.stadium.club_id,
                    self.free_club.pk,
                )

                raise RuntimeError(
                    "Forced reassignment rollback"
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        self.stadium.refresh_from_db()

        self.assertEqual(
            self.stadium.club_id,
            previous_club_id,
        )

        previous_club = Club.objects.get(
            pk=previous_club_id
        )

        destination_club = Club.objects.get(
            pk=self.free_club.pk
        )

        self.assertEqual(
            previous_club.stadium.pk,
            self.stadium.pk,
        )

        with self.assertRaises(Stadium.DoesNotExist):
            destination_club.stadium

    def test_successful_atomic_deletion(self):
        from django.db import transaction

        original = self.database_snapshot()

        stadium_id = self.stadium.pk
        club_id = self.stadium.club_id

        with transaction.atomic():
            self.stadium.delete()

            self.assertFalse(
                Stadium.objects.filter(
                    pk=stadium_id
                ).exists()
            )

        original["stadiums"] = [
            record
            for record in original["stadiums"]
            if record["id"] != stadium_id
        ]

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        club = Club.objects.get(pk=club_id)

        with self.assertRaises(Stadium.DoesNotExist):
            club.stadium

    def test_atomic_deletion_rollback(self):
        from django.db import transaction

        original = self.database_snapshot()

        stadium_id = self.stadium.pk
        club_id = self.stadium.club_id

        with self.assertRaisesMessage(
            RuntimeError,
            "Forced deletion rollback",
        ):
            with transaction.atomic():
                self.stadium.delete()

                self.assertFalse(
                    Stadium.objects.filter(
                        pk=stadium_id
                    ).exists()
                )

                raise RuntimeError(
                    "Forced deletion rollback"
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        restored = Stadium.objects.get(
            pk=stadium_id
        )

        self.assertEqual(
            restored.club_id,
            club_id,
        )

        club = Club.objects.get(pk=club_id)

        self.assertEqual(
            club.stadium.pk,
            stadium_id,
        )

    def test_multiple_writes_rollback_on_constraint_failure(self):
        from django.db import transaction, IntegrityError

        original = self.database_snapshot()

        with self.assertRaises(IntegrityError) as error:
            with transaction.atomic():
                Stadium.objects.filter(
                    pk=self.stadium.pk
                ).update(
                    capacity=85000
                )

                created = self.build_stadium(
                    self.free_club.pk,
                    name="Temporary Stadium",
                )

                created.save()

                duplicate = self.build_stadium(
                    self.free_club.pk,
                    name="Duplicate Stadium",
                )

                duplicate.save()

        diagnostic = getattr(
            error.exception.__cause__,
            "diag",
            None,
        )

        self.assertEqual(
            getattr(diagnostic, "constraint_name", None),
            "stadiums_stadium_club_id_key",
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_deferred_foreign_key_failure_at_commit(self):
        from django.db import transaction, IntegrityError

        original = self.database_snapshot()

        missing_id = self.generate_missing_club_id()

        self.assertFalse(
            Club.objects.filter(
                pk=missing_id
            ).exists()
        )

        reached_end_of_transaction = False

        with self.assertRaises(IntegrityError) as error:
            with transaction.atomic():
                Stadium.objects.filter(
                    pk=self.stadium.pk
                ).update(
                    capacity=85000
                )

                invalid = self.build_stadium(
                    missing_id
                )

                invalid.save()

                self.assertTrue(
                    Stadium.objects.filter(
                        pk=invalid.pk
                    ).exists()
                )

                reached_end_of_transaction = True

        self.assertTrue(
            reached_end_of_transaction
        )

        diagnostic = getattr(
            error.exception.__cause__,
            "diag",
            None,
        )

        self.assertEqual(
            getattr(diagnostic, "constraint_name", None),
            (
                "stadiums_stadium_club_id_"
                "06d7f87b_fk_clubs_club_id"
            ),
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_nested_transaction_savepoint_recovery(self):
        from django.db import transaction, IntegrityError

        original = self.database_snapshot()

        with transaction.atomic():
            Stadium.objects.filter(
                pk=self.stadium.pk
            ).update(
                capacity=80000
            )

            with self.assertRaises(IntegrityError):
                with transaction.atomic():
                    Stadium.objects.filter(
                        pk=self.stadium.pk
                    ).update(
                        name="Invalid Temporary Name"
                    )

                    duplicate = self.build_stadium(
                        self.occupied_club.pk
                    )

                    duplicate.save()

            self.stadium.refresh_from_db()

            self.assertEqual(
                self.stadium.capacity,
                80000,
            )

            original_name = next(
                record["name"]
                for record in original["stadiums"]
                if record["id"] == self.stadium.pk
            )

            self.assertEqual(
                self.stadium.name,
                original_name,
            )

            Stadium.objects.filter(
                pk=self.stadium.pk
            ).update(
                city="Updated Transaction City"
            )

        self.assert_updated_stadium(
            original,
            capacity=80000,
            city="Updated Transaction City",
        )

    def test_standalone_multi_batch_bulk_creation_rollback(self):
        from django.db import connection, IntegrityError

        original = self.database_snapshot()

        self.assertTrue(connection.get_autocommit())
        self.assertFalse(connection.in_atomic_block)

        with self.assertRaises(IntegrityError) as error:
            Stadium.objects.bulk_create(
                [
                    self.build_stadium(
                        self.free_club.pk,
                        name="Valid First Batch",
                    ),
                    self.build_stadium(
                        self.club_without_stadium.pk,
                        name="Invalid Second Batch",
                        capacity=-1,
                    ),
                ],
                batch_size=1,
            )

        diagnostic = getattr(
            error.exception.__cause__,
            "diag",
            None,
        )

        self.assertEqual(
            getattr(diagnostic, "constraint_name", None),
            "stadiums_stadium_capacity_check",
        )

        self.assertTrue(connection.get_autocommit())
        self.assertFalse(connection.in_atomic_block)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )


class StadiumConcurrentCreationTests(TransactionTestCase):

    def setUp(self):
        StadiumBulkOperationTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def generate_missing_club_id(self):
        return StadiumBulkOperationTests.generate_missing_club_id(
            self
        )

    def build_payload(self, club_id, name, changes=None):
        payload = self.payload.copy()

        payload.update({
            "club": club_id,
            "name": name,
        })

        if changes:
            payload.update(changes)

        return payload

    def execute_concurrent_requests(self, payloads):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections, connections

        barrier = Barrier(len(payloads))

        def worker(payload):
            close_old_connections()

            try:
                client = staff_api_client(
                    user=self.staff_user,
                    raise_request_exception=False,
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
            stadium = Stadium.objects.get(
                pk=result["data"]["id"]
            )

            StadiumCRUDTests.assert_stadium_fields(
                self,
                stadium,
                result["payload"],
            )

            StadiumCRUDTests.assert_response_fields(
                self,
                result["data"],
                stadium,
            )

            club = Club.objects.get(
                pk=stadium.club_id
            )

            self.assertEqual(
                club.stadium.pk,
                stadium.pk,
            )

            created_ids.append(stadium.pk)

        self.assertEqual(
            len(created_ids),
            len(set(created_ids)),
        )

        current = self.database_snapshot()

        self.assertEqual(
            len(current["stadiums"]),
            len(original["stadiums"]) + len(successful),
        )

        current["stadiums"] = [
            record
            for record in current["stadiums"]
            if record["id"] not in created_ids
        ]

        self.assertEqual(current, original)

    def assert_rejected_field(self, results, field):
        rejected = [
            result
            for result in results
            if result["status"] == 400
        ]

        self.assertTrue(rejected)

        for result in rejected:
            self.assertIsNotNone(result["data"])

            self.assertIn(
                field,
                result["data"],
            )

    def test_concurrent_creation_different_clubs(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_payload(
                self.free_club.pk,
                "Stadium A",
            ),
            self.build_payload(
                self.club_without_stadium.pk,
                "Stadium B",
            ),
        ])

        self.assert_creation_results(
            original,
            results,
            [201, 201],
        )

    def test_concurrent_creation_same_club(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_payload(
                self.free_club.pk,
                "Stadium A",
            ),
            self.build_payload(
                self.free_club.pk,
                "Stadium B",
            ),
        ])

        self.assert_creation_results(
            original,
            results,
            [201, 400],
        )

        self.assert_rejected_field(
            results,
            "club",
        )

        self.assertEqual(
            Stadium.objects.filter(
                club_id=self.free_club.pk
            ).count(),
            1,
        )

    def test_three_concurrent_requests_same_club(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_payload(
                self.free_club.pk,
                name,
            )
            for name in [
                "Stadium A",
                "Stadium B",
                "Stadium C",
            ]
        ])

        self.assert_creation_results(
            original,
            results,
            [201, 400, 400],
        )

        self.assert_rejected_field(
            results,
            "club",
        )

        self.assertEqual(
            Stadium.objects.filter(
                club_id=self.free_club.pk
            ).count(),
            1,
        )

    def test_concurrent_creation_occupied_club(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_payload(
                self.club.pk,
                "Stadium A",
            ),
            self.build_payload(
                self.club.pk,
                "Stadium B",
            ),
        ])

        self.assert_creation_results(
            original,
            results,
            [400, 400],
        )

        self.assert_rejected_field(
            results,
            "club",
        )

    def test_concurrent_valid_and_nonexistent_club(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_payload(
                self.free_club.pk,
                "Valid Stadium",
            ),
            self.build_payload(
                self.generate_missing_club_id(),
                "Invalid Stadium",
            ),
        ])

        self.assert_creation_results(
            original,
            results,
            [201, 400],
        )

        self.assert_rejected_field(
            results,
            "club",
        )

    def test_concurrent_valid_and_invalid_capacity(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_payload(
                self.free_club.pk,
                "Valid Stadium",
            ),
            self.build_payload(
                self.club_without_stadium.pk,
                "Invalid Capacity Stadium",
                {
                    "capacity": 0,
                },
            ),
        ])

        self.assert_creation_results(
            original,
            results,
            [201, 400],
        )

        self.assert_rejected_field(
            results,
            "capacity",
        )

        self.assertFalse(
            Stadium.objects.filter(
                club_id=self.club_without_stadium.pk
            ).exists()
        )

    def test_concurrent_valid_and_future_opening_year(self):
        from django.utils import timezone

        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_payload(
                self.free_club.pk,
                "Valid Stadium",
            ),
            self.build_payload(
                self.club_without_stadium.pk,
                "Future Stadium",
                {
                    "opened": timezone.now().year + 1,
                },
            ),
        ])

        self.assert_creation_results(
            original,
            results,
            [201, 400],
        )

        self.assert_rejected_field(
            results,
            "opened",
        )

        self.assertFalse(
            Stadium.objects.filter(
                club_id=self.club_without_stadium.pk
            ).exists()
        )

    def test_same_club_after_serializer_validation(self):
        from threading import Barrier
        from unittest.mock import patch
        from stadiums.views import StadiumViewSet

        original = self.database_snapshot()

        save_barrier = Barrier(2)

        original_perform_create = (
            StadiumViewSet.perform_create
        )

        def synchronized_create(view, serializer):
            save_barrier.wait(timeout=15)

            return original_perform_create(
                view,
                serializer,
            )

        with patch.object(
            StadiumViewSet,
            "perform_create",
            synchronized_create,
        ):
            results = self.execute_concurrent_requests([
                self.build_payload(
                    self.free_club.pk,
                    "Stadium A",
                ),
                self.build_payload(
                    self.free_club.pk,
                    "Stadium B",
                ),
            ])

        self.assert_creation_results(
            original,
            results,
            [201, 400],
        )

        self.assert_rejected_field(
            results,
            "club",
        )

        self.assertEqual(
            Stadium.objects.filter(
                club_id=self.free_club.pk
            ).count(),
            1,
        )


class StadiumConcurrentUpdateTests(TransactionTestCase):

    def setUp(self):
        StadiumBulkOperationTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def stadium_url(self, stadium):
        return f"{self.list_url}{stadium.pk}/"

    def build_request(self, stadium, payload):
        return {
            "url": self.stadium_url(stadium),
            "payload": payload,
            "stadium_id": stadium.pk,
        }

    def execute_concurrent_updates(self, requests):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections, connections

        barrier = Barrier(len(requests))

        def worker(request):
            close_old_connections()

            try:
                client = staff_api_client(
                    user=self.staff_user,
                    raise_request_exception=False,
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

    def assert_statuses(self, results, expected):
        self.assertCountEqual(
            [
                result["status"]
                for result in results
            ],
            expected,
            results,
        )

        for result in results:
            if result["status"] == 200:
                request = result["request"]

                self.assertEqual(
                    result["data"]["id"],
                    request["stadium_id"],
                )

                for field, value in request["payload"].items():
                    self.assertEqual(
                        result["data"][field],
                        value,
                    )

    def assert_database_changes(self, original, changes):
        for item in original["stadiums"]:
            if item["id"] in changes:
                item.update(
                    changes[item["id"]]
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_rejected_field(self, results, field):
        rejected = [
            result
            for result in results
            if result["status"] == 400
        ]

        self.assertTrue(rejected)

        for result in rejected:
            self.assertIsNotNone(result["data"])

            self.assertIn(
                field,
                result["data"],
            )

    def test_concurrent_updates_different_stadiums(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates([
            self.build_request(
                self.stadium,
                {"capacity": 65000},
            ),
            self.build_request(
                self.other_stadium,
                {"capacity": 45000},
            ),
        ])

        self.assert_statuses(results, [200, 200])

        self.assert_database_changes(
            original,
            {
                self.stadium.pk: {
                    "capacity": 65000,
                },
                self.other_stadium.pk: {
                    "capacity": 45000,
                },
            },
        )

    def test_concurrent_updates_different_fields(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates([
            self.build_request(
                self.stadium,
                {"name": "Anfield Updated"},
            ),
            self.build_request(
                self.stadium,
                {"capacity": 65000},
            ),
        ])

        self.assert_statuses(results, [200, 200])

        self.assert_database_changes(
            original,
            {
                self.stadium.pk: {
                    "name": "Anfield Updated",
                    "capacity": 65000,
                },
            },
        )

    def test_concurrent_updates_same_field(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates([
            self.build_request(
                self.stadium,
                {"capacity": 65000},
            ),
            self.build_request(
                self.stadium,
                {"capacity": 70000},
            ),
        ])

        self.assert_statuses(results, [200, 200])

        self.stadium.refresh_from_db()

        self.assertIn(
            self.stadium.capacity,
            [65000, 70000],
        )

        self.assert_database_changes(
            original,
            {
                self.stadium.pk: {
                    "capacity": self.stadium.capacity,
                },
            },
        )

    def test_concurrent_update_and_reassignment(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates([
            self.build_request(
                self.stadium,
                {"capacity": 65000},
            ),
            self.build_request(
                self.stadium,
                {"club": self.free_club.pk},
            ),
        ])

        self.assert_statuses(results, [200, 200])

        self.assert_database_changes(
            original,
            {
                self.stadium.pk: {
                    "capacity": 65000,
                    "club_id": self.free_club.pk,
                },
            },
        )

        self.assertFalse(
            Stadium.objects.filter(
                club_id=self.club.pk
            ).exists()
        )

        self.assertEqual(
            Club.objects.get(
                pk=self.free_club.pk
            ).stadium.pk,
            self.stadium.pk,
        )

    def test_concurrent_reassignment_different_clubs(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates([
            self.build_request(
                self.stadium,
                {"club": self.free_club.pk},
            ),
            self.build_request(
                self.other_stadium,
                {"club": self.club_without_stadium.pk},
            ),
        ])

        self.assert_statuses(results, [200, 200])

        self.assert_database_changes(
            original,
            {
                self.stadium.pk: {
                    "club_id": self.free_club.pk,
                },
                self.other_stadium.pk: {
                    "club_id": self.club_without_stadium.pk,
                },
            },
        )

    def test_concurrent_reassignment_same_club(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates([
            self.build_request(
                self.stadium,
                {
                    "club": self.free_club.pk,
                    "name": "Stadium A Updated",
                },
            ),
            self.build_request(
                self.other_stadium,
                {
                    "club": self.free_club.pk,
                    "name": "Stadium B Updated",
                },
            ),
        ])

        self.assert_statuses(results, [200, 400])

        self.assert_rejected_field(
            results,
            "club",
        )

        successful = next(
            result
            for result in results
            if result["status"] == 200
        )

        stadium_id = successful["request"]["stadium_id"]

        self.assert_database_changes(
            original,
            {
                stadium_id: {
                    "club_id": self.free_club.pk,
                    "name": successful["request"]["payload"]["name"],
                },
            },
        )

        self.assertEqual(
            Stadium.objects.filter(
                club_id=self.free_club.pk
            ).count(),
            1,
        )

    def test_concurrent_valid_and_invalid_capacity(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_updates([
            self.build_request(
                self.stadium,
                {"name": "Valid Stadium Update"},
            ),
            self.build_request(
                self.stadium,
                {
                    "name": "Invalid Stadium Update",
                    "capacity": 0,
                },
            ),
        ])

        self.assert_statuses(results, [200, 400])

        self.assert_rejected_field(
            results,
            "capacity",
        )

        self.assert_database_changes(
            original,
            {
                self.stadium.pk: {
                    "name": "Valid Stadium Update",
                },
            },
        )

    def test_concurrent_valid_and_invalid_opening_year(self):
        from django.utils import timezone

        original = self.database_snapshot()

        results = self.execute_concurrent_updates([
            self.build_request(
                self.stadium,
                {"capacity": 65000},
            ),
            self.build_request(
                self.stadium,
                {
                    "capacity": 70000,
                    "opened": timezone.now().year + 1,
                },
            ),
        ])

        self.assert_statuses(results, [200, 400])

        self.assert_rejected_field(
            results,
            "opened",
        )

        self.assert_database_changes(
            original,
            {
                self.stadium.pk: {
                    "capacity": 65000,
                },
            },
        )


class StadiumConcurrentDeletionTests(TransactionTestCase):

    def setUp(self):
        StadiumBulkOperationTests.setUp(self)

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def build_request(
        self,
        stadium_id,
        method="delete",
        payload=None,
    ):
        return {
            "url": f"{self.list_url}{stadium_id}/",
            "stadium_id": stadium_id,
            "method": method,
            "payload": payload,
        }

    def execute_concurrent_requests(self, requests):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections, connections

        barrier = Barrier(len(requests))

        def worker(request):
            close_old_connections()

            try:
                client = staff_api_client(
                    user=self.staff_user,
                    raise_request_exception=False,
                )

                barrier.wait(timeout=15)

                if request["method"] == "delete":
                    response = client.delete(
                        request["url"]
                    )
                else:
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
        updates=None,
    ):
        updates = updates or {}

        original["stadiums"] = [
            item
            for item in original["stadiums"]
            if item["id"] not in deleted_ids
        ]

        for item in original["stadiums"]:
            if item["id"] in updates:
                item.update(updates[item["id"]])

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        for stadium_id in deleted_ids:
            self.assertFalse(
                Stadium.objects.filter(
                    pk=stadium_id
                ).exists()
            )

    def assert_update_and_deletion(
        self,
        results,
        allowed_update_statuses,
    ):
        update = next(
            result
            for result in results
            if result["request"]["method"] == "patch"
        )

        deletion = next(
            result
            for result in results
            if result["request"]["method"] == "delete"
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

        if update["status"] == 200:
            self.assertEqual(
                update["data"]["id"],
                update["request"]["stadium_id"],
            )

            for field, value in (
                update["request"]["payload"].items()
            ):
                self.assertEqual(
                    update["data"][field],
                    value,
                )

        return update

    def test_concurrent_deletion_different_stadiums(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_request(self.stadium.pk),
            self.build_request(self.other_stadium.pk),
        ])

        self.assert_statuses(results, [204, 204])

        self.assert_database_changes(
            original,
            [
                self.stadium.pk,
                self.other_stadium.pk,
            ],
        )

    def test_concurrent_deletion_same_stadium(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_request(self.stadium.pk),
            self.build_request(self.stadium.pk),
        ])

        self.assert_statuses(results, [204, 404])

        self.assert_database_changes(
            original,
            [self.stadium.pk],
        )

    def test_concurrent_invalid_update_and_deletion(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_request(
                self.stadium.pk,
                method="patch",
                payload={
                    "name": "Invalid Stadium Update",
                    "capacity": 0,
                },
            ),
            self.build_request(self.stadium.pk),
        ])

        update = self.assert_update_and_deletion(
            results,
            [400, 404],
        )

        if update["status"] == 400:
            self.assertIn(
                "capacity",
                update["data"],
            )

        self.assert_database_changes(
            original,
            [self.stadium.pk],
        )

    def test_concurrent_reassignment_and_deletion(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_request(
                self.stadium.pk,
                method="patch",
                payload={
                    "club": self.free_club.pk,
                },
            ),
            self.build_request(self.stadium.pk),
        ])

        self.assert_update_and_deletion(
            results,
            [200, 404],
        )

        self.assert_database_changes(
            original,
            [self.stadium.pk],
        )

        self.assertFalse(
            Stadium.objects.filter(
                club_id=self.free_club.pk
            ).exists()
        )

        self.assertFalse(
            Stadium.objects.filter(
                club_id=self.club.pk
            ).exists()
        )

    def test_concurrent_update_and_delete_different_stadiums(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_request(
                self.stadium.pk,
                method="patch",
                payload={
                    "capacity": 65000,
                },
            ),
            self.build_request(self.other_stadium.pk),
        ])

        self.assert_update_and_deletion(
            results,
            [200],
        )

        self.assert_database_changes(
            original,
            [self.other_stadium.pk],
            updates={
                self.stadium.pk: {
                    "capacity": 65000,
                },
            },
        )

    def test_concurrent_update_and_delete_same_stadium(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_request(
                self.stadium.pk,
                method="patch",
                payload={
                    "capacity": 65000,
                },
            ),
            self.build_request(self.stadium.pk),
        ])

        self.assert_update_and_deletion(
            results,
            [200, 404],
        )

        self.assert_database_changes(
            original,
            [self.stadium.pk],
        )

    def test_concurrent_existing_and_nonexistent_deletion(self):
        original = self.database_snapshot()

        missing_id = (
            Stadium.objects.order_by("-pk")
            .values_list("pk", flat=True)
            .first() + 1000
        )

        results = self.execute_concurrent_requests([
            self.build_request(self.stadium.pk),
            self.build_request(missing_id),
        ])

        self.assert_statuses(results, [204, 404])

        for result in results:
            expected = (
                404
                if result["request"]["stadium_id"] == missing_id
                else 204
            )

            self.assertEqual(
                result["status"],
                expected,
            )

        self.assert_database_changes(
            original,
            [self.stadium.pk],
        )

    def test_three_concurrent_deletions_same_stadium(self):
        original = self.database_snapshot()

        results = self.execute_concurrent_requests([
            self.build_request(self.stadium.pk),
            self.build_request(self.stadium.pk),
            self.build_request(self.stadium.pk),
        ])

        self.assert_statuses(
            results,
            [204, 404, 404],
        )

        self.assert_database_changes(
            original,
            [self.stadium.pk],
        )


class StadiumDestinationRaceTests(TransactionTestCase):

    def setUp(self):
        StadiumBulkOperationTests.setUp(self)

        self.destination_id = self.club_without_stadium.pk

        self.race_payload = {
            "name": "Destination Test Stadium",
            "city": "Milan",
            "capacity": 75000,
            "opened": 1926,
            "club": self.destination_id,
        }

    def stadium_snapshot(self):
        return StadiumCRUDTests.stadium_snapshot(self)

    def database_snapshot(self):
        return StadiumCRUDTests.database_snapshot(self)

    def execute_request(self, action):
        client = staff_api_client(user=self.staff_user, raise_request_exception=False)

        if action == "create":
            return client.post(
                self.list_url,
                self.race_payload,
                format="json",
            )

        return client.patch(
            self.detail_url,
            {
                "club": self.destination_id,
                "capacity": 65000,
            },
            format="json",
        )

    def assert_destination_deleted_during_request(
        self,
        action,
    ):
        from unittest.mock import patch
        from stadiums.views import StadiumViewSet

        original = self.database_snapshot()

        method_name = f"perform_{action}"

        original_method = getattr(
            StadiumViewSet,
            method_name,
        )

        def delete_destination(view, serializer):
            Club.objects.filter(
                pk=self.destination_id
            ).delete()

            return original_method(
                view,
                serializer,
            )

        with patch.object(
            StadiumViewSet,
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
        from stadiums.views import StadiumViewSet

        original = self.database_snapshot()

        missing_club_id = (
            StadiumBulkOperationTests
            .generate_missing_club_id(self)
        )

        method_name = f"perform_{action}"

        original_method = getattr(
            StadiumViewSet,
            method_name,
        )

        def invalid_destination(view, serializer):
            original_method(
                view,
                serializer,
            )

            Stadium.objects.filter(
                pk=serializer.instance.pk
            ).update(
                club_id=missing_club_id
            )

            with connection.cursor() as cursor:
                cursor.execute(
                    "SET CONSTRAINTS ALL IMMEDIATE"
                )

        with patch.object(
            StadiumViewSet,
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
        from stadiums.views import StadiumViewSet

        original = self.database_snapshot()

        method_name = f"perform_{action}"

        original_method = getattr(
            StadiumViewSet,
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
            StadiumViewSet,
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


class StadiumModelStringRepresentationTests(TestCase):

    def setUp(self):
        StadiumAPITests.setUp(self)

    def test_stadium_string_representation(self):
        stadium = Stadium.objects.get(
            pk=self.stadium.pk,
        )

        self.assertEqual(
            str(stadium),
            "Anfield",
        )
