from django.test import TestCase

from datetime import date
from rest_framework.test import APIClient
from rest_framework import status

from leagues.models import League
from clubs.models import Club
from players.models import Player
# Create your tests here.

class PlayerAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.league = League.objects.create(name="Premier League", country="England")
        self.club = Club.objects.create(
            name="Manchester United",
            short_name="Man Utd",
            league=self.league,
            city="Manchester",
            founded=1878,
            stadium_name="Old Trafford"
        )
        self.player = Player.objects.create(
            first_name="Cristiano",
            last_name="Ronaldo",
            position="FWD",
            nationality="Portuguese",
            club=self.club,
            date_of_birth=date(1985, 2, 5)
        )

    def test_get_players(self):
        response = self.client.get('/api/players/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['first_name'], 'Cristiano')

    def test_get_player_by_id(self):
        response = self.client.get(
            f"/api/players/{self.player.id}/"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filter_players_by_position(self):
        response = self.client.get(
            "/api/players/?position=FWD"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_filter_players_by_club(self):
        response = self.client.get(
            f"/api/players/?club={self.club.id}"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_create_player(self):
        payload = {
            "first_name": "New",
            "last_name": "Forward",
            "date_of_birth": "2002-06-15",
            "nationality": "English",
            "club": self.club.id,
            "position": "FWD",
            "shirt_number": 9,
        }

        response = self.client.post(
            "/api/players/",
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    def test_patch_player(self):
        response = self.client.patch(
            f"/api/players/{self.player.id}/",
            {"shirt_number": 5},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.player.refresh_from_db()
        self.assertEqual(self.player.shirt_number, 5)

    def test_delete_player(self):
        response = self.client.delete(
            f"/api/players/{self.player.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Player.objects.filter(id=self.player.id).exists()
        )


class PlayerCRUDTests(TestCase):

    def setUp(self):
        from django.urls import reverse

        PlayerAPITests.setUp(self)

        self.list_url = reverse("player-list")
        self.detail_url = reverse(
            "player-detail",
            args=[self.player.pk],
        )
        self.missing_url = reverse(
            "player-detail",
            args=[999999],
        )

        self.payload = {
            "first_name": "Mohamed",
            "last_name": "Salah",
            "date_of_birth": "1992-06-15",
            "nationality": "Egyptian",
            "club": self.club.pk,
            "position": "FWD",
            "shirt_number": 11,
        }

    def player_snapshot(self):
        return list(
            Player.objects.order_by("pk").values()
        )

    def assert_player_fields(self, player, payload):
        self.assertEqual(
            player.first_name,
            payload["first_name"],
        )
        self.assertEqual(
            player.last_name,
            payload["last_name"],
        )
        self.assertEqual(
            player.date_of_birth.isoformat(),
            payload["date_of_birth"],
        )
        self.assertEqual(
            player.nationality,
            payload["nationality"],
        )
        self.assertEqual(
            player.club_id,
            payload["club"],
        )
        self.assertEqual(
            player.position,
            payload["position"],
        )
        self.assertEqual(
            player.shirt_number,
            payload["shirt_number"],
        )

    def test_empty_player_list(self):
        Player.objects.all().delete()

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])
        self.assertEqual(Player.objects.count(), 0)

    def test_list_multiple_players(self):
        second_player = Player.objects.create(
            first_name="Bruno",
            last_name="Fernandes",
            date_of_birth=date(1994, 9, 8),
            nationality="Portuguese",
            club=self.club,
            position="MID",
            shirt_number=8,
        )

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)
        self.assertEqual(
            {item["id"] for item in response.data},
            {self.player.pk, second_player.pk},
        )

    def test_retrieve_complete_player_details(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)

        expected = {
            "id": self.player.pk,
            "first_name": "Cristiano",
            "last_name": "Ronaldo",
            "date_of_birth": "1985-02-05",
            "nationality": "Portuguese",
            "club": self.club.pk,
            "position": "FWD",
            "shirt_number": None,
        }

        self.assertEqual(dict(response.data), expected)

    def test_create_player_persists_all_fields(self):
        original_count = Player.objects.count()
        original_players = self.player_snapshot()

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

        self.assertEqual(
            Player.objects.count(),
            original_count + 1,
        )

        created_player = Player.objects.get(
            pk=response.data["id"]
        )

        self.assert_player_fields(
            created_player,
            self.payload,
        )

        for field, value in self.payload.items():
            self.assertEqual(response.data[field], value)

        self.assertEqual(
            list(
                Player.objects.exclude(
                    pk=created_player.pk
                ).order_by("pk").values()
            ),
            original_players,
        )

    def test_full_player_update(self):
        original_count = Player.objects.count()
        original_id = self.player.pk

        response = self.client.put(
            self.detail_url,
            self.payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.player.refresh_from_db()

        self.assertEqual(self.player.pk, original_id)
        self.assertEqual(
            Player.objects.count(),
            original_count,
        )

        self.assert_player_fields(
            self.player,
            self.payload,
        )

        for field, value in self.payload.items():
            self.assertEqual(response.data[field], value)

    def test_partial_update_preserves_other_fields(self):
        expected = self.player_snapshot()
        expected[0]["shirt_number"] = 7

        response = self.client.patch(
            self.detail_url,
            {"shirt_number": 7},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["shirt_number"], 7)
        self.assertEqual(
            self.player_snapshot(),
            expected,
        )

    def test_retrieve_nonexistent_player(self):
        original = self.player_snapshot()

        response = self.client.get(self.missing_url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.player_snapshot(), original)

    def test_patch_nonexistent_player(self):
        original = self.player_snapshot()

        response = self.client.patch(
            self.missing_url,
            {"shirt_number": 10},
            format="json",
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.player_snapshot(), original)

    def test_put_nonexistent_player(self):
        original = self.player_snapshot()

        response = self.client.put(
            self.missing_url,
            self.payload,
            format="json",
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.player_snapshot(), original)

    def test_delete_nonexistent_player(self):
        original = self.player_snapshot()

        response = self.client.delete(self.missing_url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.player_snapshot(), original)


class PlayerFieldValidationTests(TestCase):

    def setUp(self):
        PlayerCRUDTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def assert_invalid_creation(self, payload, field):
        original = self.player_snapshot()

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
            self.player_snapshot(),
            original,
        )

    def assert_valid_creation(self, payload):
        original_count = Player.objects.count()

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

        self.assertEqual(
            Player.objects.count(),
            original_count + 1,
        )

        return Player.objects.get(
            pk=response.data["id"]
        )

    def test_missing_required_fields(self):
        required_fields = (
            "first_name",
            "last_name",
            "date_of_birth",
            "nationality",
            "club",
            "position",
        )

        for field in required_fields:
            with self.subTest(field=field):
                payload = self.payload.copy()
                payload.pop(field)

                self.assert_invalid_creation(
                    payload,
                    field,
                )

    def test_null_required_fields(self):
        required_fields = (
            "first_name",
            "last_name",
            "date_of_birth",
            "nationality",
            "club",
            "position",
        )

        for field in required_fields:
            with self.subTest(field=field):
                payload = {
                    **self.payload,
                    field: None,
                }

                self.assert_invalid_creation(
                    payload,
                    field,
                )

    def test_empty_required_text_fields(self):
        for field in (
            "first_name",
            "last_name",
            "nationality",
        ):
            with self.subTest(field=field):
                self.assert_invalid_creation(
                    {
                        **self.payload,
                        field: "",
                    },
                    field,
                )

    def test_whitespace_only_text_fields(self):
        for field in (
            "first_name",
            "last_name",
            "nationality",
        ):
            with self.subTest(field=field):
                self.assert_invalid_creation(
                    {
                        **self.payload,
                        field: "   ",
                    },
                    field,
                )

    def test_first_name_exceeds_max_length(self):
        self.assert_invalid_creation(
            {
                **self.payload,
                "first_name": "A" * 51,
            },
            "first_name",
        )

    def test_last_name_exceeds_max_length(self):
        self.assert_invalid_creation(
            {
                **self.payload,
                "last_name": "B" * 51,
            },
            "last_name",
        )

    def test_nationality_exceeds_max_length(self):
        self.assert_invalid_creation(
            {
                **self.payload,
                "nationality": "C" * 51,
            },
            "nationality",
        )

    def test_text_fields_at_maximum_length(self):
        payload = {
            **self.payload,
            "first_name": "A" * 50,
            "last_name": "B" * 50,
            "nationality": "C" * 50,
        }

        player = self.assert_valid_creation(payload)

        self.assertEqual(
            player.first_name,
            payload["first_name"],
        )
        self.assertEqual(
            player.last_name,
            payload["last_name"],
        )
        self.assertEqual(
            player.nationality,
            payload["nationality"],
        )

    def test_create_without_shirt_number(self):
        payload = self.payload.copy()
        payload.pop("shirt_number")

        player = self.assert_valid_creation(payload)

        self.assertIsNone(player.shirt_number)

    def test_create_with_null_shirt_number(self):
        player = self.assert_valid_creation({
            **self.payload,
            "shirt_number": None,
        })

        self.assertIsNone(player.shirt_number)

    def test_patch_shirt_number_to_null(self):
        self.player.shirt_number = 7
        self.player.save(
            update_fields=["shirt_number"]
        )

        expected = self.player_snapshot()
        expected[0]["shirt_number"] = None

        response = self.client.patch(
            self.detail_url,
            {"shirt_number": None},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["shirt_number"])
        self.assertEqual(
            self.player_snapshot(),
            expected,
        )

    def test_incomplete_put_request(self):
        original = self.player_snapshot()

        response = self.client.put(
            self.detail_url,
            {"first_name": "Updated"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        for field in (
            "last_name",
            "date_of_birth",
            "nationality",
            "club",
            "position",
        ):
            self.assertIn(field, response.data)

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_empty_patch_request(self):
        original = self.player_snapshot()

        response = self.client.patch(
            self.detail_url,
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_invalid_patch_preserves_existing_data(self):
        original = self.player_snapshot()

        response = self.client.patch(
            self.detail_url,
            {
                "first_name": "",
                "shirt_number": 10,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("first_name", response.data)

        self.assertEqual(
            self.player_snapshot(),
            original,
        )


class PlayerDateOfBirthTests(TestCase):

    def setUp(self):
        PlayerCRUDTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def assert_invalid_creation(self, payload, field):
        PlayerFieldValidationTests.assert_invalid_creation(
            self,
            payload,
            field,
        )

    def assert_valid_creation(self, payload):
        return PlayerFieldValidationTests.assert_valid_creation(
            self,
            payload,
        )

    def assert_invalid_date_update(self, value):
        original = self.player_snapshot()

        response = self.client.patch(
            self.detail_url,
            {"date_of_birth": value},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data,
        )
        self.assertIn("date_of_birth", response.data)

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_valid_date_of_birth(self):
        player = self.assert_valid_creation({
            **self.payload,
            "date_of_birth": "2000-05-15",
        })

        self.assertEqual(
            player.date_of_birth,
            date(2000, 5, 15),
        )

    def test_valid_leap_year_date(self):
        player = self.assert_valid_creation({
            **self.payload,
            "date_of_birth": "2004-02-29",
        })

        self.assertEqual(
            player.date_of_birth,
            date(2004, 2, 29),
        )

    def test_invalid_leap_year_date(self):
        self.assert_invalid_creation(
            {
                **self.payload,
                "date_of_birth": "2003-02-29",
            },
            "date_of_birth",
        )

    def test_invalid_calendar_date(self):
        self.assert_invalid_creation(
            {
                **self.payload,
                "date_of_birth": "2000-04-31",
            },
            "date_of_birth",
        )

    def test_invalid_date_format(self):
        self.assert_invalid_creation(
            {
                **self.payload,
                "date_of_birth": "15/06/2000",
            },
            "date_of_birth",
        )

    def test_non_date_text(self):
        self.assert_invalid_creation(
            {
                **self.payload,
                "date_of_birth": "not-a-date",
            },
            "date_of_birth",
        )

    def test_future_date_of_birth(self):
        from datetime import timedelta
        from django.utils import timezone

        future_date = (
            timezone.localdate() + timedelta(days=1)
        ).isoformat()

        self.assert_invalid_creation(
            {
                **self.payload,
                "date_of_birth": future_date,
            },
            "date_of_birth",
        )

    def test_valid_date_of_birth_update(self):
        expected = self.player_snapshot()
        expected[0]["date_of_birth"] = date(
            1985, 2, 6
        )

        response = self.client.patch(
            self.detail_url,
            {"date_of_birth": "1985-02-06"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["date_of_birth"],
            "1985-02-06",
        )
        self.assertEqual(
            self.player_snapshot(),
            expected,
        )

    def test_invalid_date_of_birth_update(self):
        self.assert_invalid_date_update(
            "1985-02-30"
        )

    def test_future_date_of_birth_update(self):
        from datetime import timedelta
        from django.utils import timezone

        future_date = (
            timezone.localdate() + timedelta(days=1)
        ).isoformat()

        self.assert_invalid_date_update(
            future_date
        )


class PlayerPositionValidationTests(TestCase):

    def setUp(self):
        PlayerCRUDTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def assert_valid_creation(self, payload):
        return PlayerFieldValidationTests.assert_valid_creation(
            self,
            payload,
        )

    def assert_invalid_creation(self, payload, field):
        PlayerFieldValidationTests.assert_invalid_creation(
            self,
            payload,
            field,
        )

    def assert_valid_position(self, position):
        player = self.assert_valid_creation({
            **self.payload,
            "position": position,
        })

        self.assertEqual(player.position, position)

    def assert_invalid_position(self, position):
        self.assert_invalid_creation(
            {
                **self.payload,
                "position": position,
            },
            "position",
        )

    def test_create_goalkeeper(self):
        self.assert_valid_position("GK")

    def test_create_defender(self):
        self.assert_valid_position("DEF")

    def test_create_midfielder(self):
        self.assert_valid_position("MID")

    def test_create_forward(self):
        self.assert_valid_position("FWD")

    def test_reject_legacy_forward_position(self):
        self.assert_invalid_position("FW")

    def test_reject_unsupported_position(self):
        self.assert_invalid_position("XYZ")

    def test_reject_lowercase_position(self):
        self.assert_invalid_position("fwd")

    def test_reject_full_position_name(self):
        self.assert_invalid_position("Forward")

    def test_reject_empty_position(self):
        self.assert_invalid_position("")

    def test_reject_numeric_position(self):
        self.assert_invalid_position(123)

    def test_patch_valid_position(self):
        expected = self.player_snapshot()
        expected[0]["position"] = "MID"

        response = self.client.patch(
            self.detail_url,
            {"position": "MID"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["position"], "MID")

        self.assertEqual(
            self.player_snapshot(),
            expected,
        )

    def test_patch_invalid_position(self):
        original = self.player_snapshot()

        response = self.client.patch(
            self.detail_url,
            {
                "position": "FW",
                "shirt_number": 10,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("position", response.data)

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_put_valid_position(self):
        original_count = Player.objects.count()

        payload = {
            **self.payload,
            "position": "DEF",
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

        self.player.refresh_from_db()

        PlayerCRUDTests.assert_player_fields(
            self,
            self.player,
            payload,
        )

        self.assertEqual(
            response.data["position"],
            "DEF",
        )

        self.assertEqual(
            Player.objects.count(),
            original_count,
        )

    def test_put_invalid_position(self):
        original = self.player_snapshot()

        response = self.client.put(
            self.detail_url,
            {
                **self.payload,
                "position": "INVALID",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("position", response.data)

        self.assertEqual(
            self.player_snapshot(),
            original,
        )


class PlayerShirtNumberValidationTests(TestCase):

    def setUp(self):
        PlayerCRUDTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def assert_valid_creation(self, payload):
        return PlayerFieldValidationTests.assert_valid_creation(
            self,
            payload,
        )

    def assert_invalid_creation(self, payload, field):
        PlayerFieldValidationTests.assert_invalid_creation(
            self,
            payload,
            field,
        )

    def assert_valid_shirt_number(self, number):
        player = self.assert_valid_creation({
            **self.payload,
            "shirt_number": number,
        })

        self.assertEqual(
            player.shirt_number,
            number,
        )

    def assert_invalid_shirt_number(self, number):
        self.assert_invalid_creation(
            {
                **self.payload,
                "shirt_number": number,
            },
            "shirt_number",
        )

    def test_valid_shirt_number(self):
        self.assert_valid_shirt_number(7)

    def test_minimum_positive_shirt_number(self):
        self.assert_valid_shirt_number(1)

    def test_shirt_number_ninety_nine(self):
        self.assert_valid_shirt_number(99)

    def test_zero_shirt_number_current_behaviour(self):
        self.assert_valid_shirt_number(0)

    def test_shirt_number_above_ninety_nine(self):
        self.assert_valid_shirt_number(100)

    def test_negative_shirt_number(self):
        self.assert_invalid_shirt_number(-1)

    def test_fractional_shirt_number(self):
        self.assert_invalid_shirt_number(7.5)

    def test_non_numeric_shirt_number(self):
        self.assert_invalid_shirt_number("seven")

    def test_shirt_number_integer_overflow(self):
        self.assert_invalid_shirt_number(2147483648)

    def test_duplicate_shirt_number_current_behaviour(self):
        self.player.shirt_number = 11
        self.player.save(
            update_fields=["shirt_number"]
        )

        player = self.assert_valid_creation({
            **self.payload,
            "shirt_number": 11,
        })

        self.assertNotEqual(
            player.pk,
            self.player.pk,
        )

        self.assertEqual(
            Player.objects.filter(
                club=self.club,
                shirt_number=11,
            ).count(),
            2,
        )

    def test_patch_valid_shirt_number(self):
        expected = self.player_snapshot()
        expected[0]["shirt_number"] = 10

        response = self.client.patch(
            self.detail_url,
            {"shirt_number": 10},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["shirt_number"],
            10,
        )

        self.assertEqual(
            self.player_snapshot(),
            expected,
        )

    def test_patch_negative_shirt_number(self):
        original = self.player_snapshot()

        response = self.client.patch(
            self.detail_url,
            {
                "shirt_number": -10,
                "first_name": "Updated",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("shirt_number", response.data)

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_put_valid_shirt_number(self):
        payload = {
            **self.payload,
            "shirt_number": 18,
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

        self.player.refresh_from_db()

        PlayerCRUDTests.assert_player_fields(
            self,
            self.player,
            payload,
        )

        self.assertEqual(
            response.data["shirt_number"],
            18,
        )

    def test_put_invalid_shirt_number(self):
        original = self.player_snapshot()

        response = self.client.put(
            self.detail_url,
            {
                **self.payload,
                "shirt_number": -5,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("shirt_number", response.data)

        self.assertEqual(
            self.player_snapshot(),
            original,
        )


class PlayerClubValidationTests(TestCase):

    def setUp(self):
        PlayerCRUDTests.setUp(self)

        self.other_club = Club.objects.create(
            name="Liverpool",
            short_name="Liverpool",
            league=self.league,
            city="Liverpool",
            founded=1892,
            stadium_name="Anfield",
        )

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def database_snapshot(self):
        return {
            "players": self.player_snapshot(),
            "clubs": list(
                Club.objects.order_by("pk").values()
            ),
            "leagues": list(
                League.objects.order_by("pk").values()
            ),
        }

    def assert_valid_creation(self, payload):
        return PlayerFieldValidationTests.assert_valid_creation(
            self,
            payload,
        )

    def assert_invalid_club_creation(self, club_id):
        original = self.database_snapshot()

        PlayerFieldValidationTests.assert_invalid_creation(
            self,
            {
                **self.payload,
                "club": club_id,
            },
            "club",
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def assert_invalid_club_update(self, club_id):
        original = self.database_snapshot()

        response = self.client.patch(
            self.detail_url,
            {
                "club": club_id,
                "shirt_number": 20,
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

    def test_create_player_with_existing_club(self):
        player = self.assert_valid_creation(
            self.payload.copy()
        )

        self.assertEqual(
            player.club_id,
            self.club.pk,
        )

    def test_create_player_with_another_club(self):
        player = self.assert_valid_creation({
            **self.payload,
            "club": self.other_club.pk,
        })

        self.assertEqual(
            player.club_id,
            self.other_club.pk,
        )

        self.player.refresh_from_db()

        self.assertEqual(
            self.player.club_id,
            self.club.pk,
        )

    def test_create_with_nonexistent_club(self):
        self.assert_invalid_club_creation(999999)

    def test_create_with_negative_club_id(self):
        self.assert_invalid_club_creation(-1)

    def test_create_with_zero_club_id(self):
        self.assert_invalid_club_creation(0)

    def test_create_with_non_numeric_club_id(self):
        self.assert_invalid_club_creation("invalid")

    def test_create_with_fractional_club_id(self):
        self.assert_invalid_club_creation(1.5)

    def test_create_with_empty_club_id(self):
        self.assert_invalid_club_creation("")

    def test_patch_transfer_to_another_club(self):
        expected = self.database_snapshot()

        expected["players"][0]["club_id"] = (
            self.other_club.pk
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

        self.assertEqual(
            response.data["club"],
            self.other_club.pk,
        )

        self.assertEqual(
            self.database_snapshot(),
            expected,
        )

        self.assertFalse(
            self.club.players.filter(
                pk=self.player.pk
            ).exists()
        )

        self.assertTrue(
            self.other_club.players.filter(
                pk=self.player.pk
            ).exists()
        )

    def test_patch_transfer_to_nonexistent_club(self):
        self.assert_invalid_club_update(999999)

    def test_patch_club_to_null(self):
        self.assert_invalid_club_update(None)

    def test_put_transfer_to_another_club(self):
        original = self.database_snapshot()

        payload = {
            **self.payload,
            "club": self.other_club.pk,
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

        self.player.refresh_from_db()

        PlayerCRUDTests.assert_player_fields(
            self,
            self.player,
            payload,
        )

        self.assertEqual(
            response.data["club"],
            self.other_club.pk,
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

        self.assertEqual(
            len(current["players"]),
            len(original["players"]),
        )

    def test_put_invalid_club_relationship(self):
        original = self.database_snapshot()

        response = self.client.put(
            self.detail_url,
            {
                **self.payload,
                "club": 999999,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("club", response.data)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_put_without_required_club(self):
        original = self.database_snapshot()

        payload = self.payload.copy()
        payload.pop("club")

        response = self.client.put(
            self.detail_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("club", response.data)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )


class PlayerClubFilteringTests(TestCase):

    def setUp(self):
        PlayerClubValidationTests.setUp(self)

        self.empty_club = Club.objects.create(
            name="Chelsea",
            short_name="Chelsea",
            league=self.league,
            city="London",
            founded=1905,
            stadium_name="Stamford Bridge",
        )

        self.second_player = Player.objects.create(
            first_name="Bruno",
            last_name="Fernandes",
            date_of_birth=date(1994, 9, 8),
            nationality="Portuguese",
            club=self.club,
            position="MID",
            shirt_number=8,
        )

        self.other_player = Player.objects.create(
            first_name="Mohamed",
            last_name="Salah",
            date_of_birth=date(1992, 6, 15),
            nationality="Egyptian",
            club=self.other_club,
            position="FWD",
            shirt_number=11,
        )

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def assert_filter_results(
        self,
        params,
        expected_ids,
    ):
        original = self.player_snapshot()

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

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def assert_invalid_club_filter(self, value):
        original = self.player_snapshot()

        self.client.raise_request_exception = False

        response = self.client.get(
            self.list_url,
            {"club": value},
        )

        self.assertEqual(
            response.status_code,
            400,
            response.content,
        )

        self.assertIn("club", response.data)

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_filter_by_existing_club(self):
        self.assert_filter_results(
            {"club": self.club.pk},
            [
                self.player.pk,
                self.second_player.pk,
            ],
        )

    def test_filter_by_another_club(self):
        self.assert_filter_results(
            {"club": self.other_club.pk},
            [self.other_player.pk],
        )

    def test_filter_multiple_players_from_same_club(self):
        response = self.client.get(
            self.list_url,
            {"club": self.club.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)

        self.assertTrue(
            all(
                item["club"] == self.club.pk
                for item in response.data
            )
        )

        self.assertCountEqual(
            [item["id"] for item in response.data],
            [
                self.player.pk,
                self.second_player.pk,
            ],
        )

    def test_filter_existing_club_without_players(self):
        self.assert_filter_results(
            {"club": self.empty_club.pk},
            [],
        )

    def test_filter_nonexistent_club(self):
        self.assert_filter_results(
            {"club": 999999},
            [],
        )

    def test_empty_club_filter(self):
        self.assert_filter_results(
            {"club": ""},
            [
                self.player.pk,
                self.second_player.pk,
                self.other_player.pk,
            ],
        )

    def test_no_club_filter(self):
        self.assert_filter_results(
            {},
            [
                self.player.pk,
                self.second_player.pk,
                self.other_player.pk,
            ],
        )

    def test_negative_club_filter(self):
        self.assert_invalid_club_filter(-1)

    def test_zero_club_filter(self):
        self.assert_invalid_club_filter(0)

    def test_non_numeric_club_filter(self):
        self.assert_invalid_club_filter("invalid")

    def test_fractional_club_filter(self):
        self.assert_invalid_club_filter("1.5")

    def test_whitespace_only_club_filter(self):
        self.assert_invalid_club_filter("   ")

    def test_club_filter_integer_overflow(self):
        self.assert_invalid_club_filter(
            "9223372036854775808"
        )


class PlayerPositionFilteringTests(TestCase):

    def setUp(self):
        PlayerClubFilteringTests.setUp(self)

        self.goalkeeper = Player.objects.create(
            first_name="Alisson",
            last_name="Becker",
            date_of_birth=date(1992, 10, 2),
            nationality="Brazilian",
            club=self.other_club,
            position="GK",
            shirt_number=1,
        )

        self.defender = Player.objects.create(
            first_name="Virgil",
            last_name="van Dijk",
            date_of_birth=date(1991, 7, 8),
            nationality="Dutch",
            club=self.other_club,
            position="DEF",
            shirt_number=4,
        )

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def assert_filter_results(
        self,
        params,
        expected_ids,
    ):
        PlayerClubFilteringTests.assert_filter_results(
            self,
            params,
            expected_ids,
        )

    def assert_invalid_position_filter(self, value):
        original = self.player_snapshot()

        self.client.raise_request_exception = False

        response = self.client.get(
            self.list_url,
            {"position": value},
        )

        self.assertEqual(
            response.status_code,
            400,
            response.content,
        )

        self.assertIn("position", response.data)

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_filter_goalkeepers(self):
        self.assert_filter_results(
            {"position": "GK"},
            [self.goalkeeper.pk],
        )

    def test_filter_defenders(self):
        self.assert_filter_results(
            {"position": "DEF"},
            [self.defender.pk],
        )

    def test_filter_midfielders(self):
        self.assert_filter_results(
            {"position": "MID"},
            [self.second_player.pk],
        )

    def test_filter_forwards(self):
        self.assert_filter_results(
            {"position": "FWD"},
            [
                self.player.pk,
                self.other_player.pk,
            ],
        )

    def test_lowercase_position_filter(self):
        self.assert_filter_results(
            {"position": "fwd"},
            [
                self.player.pk,
                self.other_player.pk,
            ],
        )

    def test_mixed_case_position_filter(self):
        self.assert_filter_results(
            {"position": "mId"},
            [self.second_player.pk],
        )

    def test_valid_position_without_matching_players(self):
        self.goalkeeper.delete()

        self.assert_filter_results(
            {"position": "GK"},
            [],
        )

    def test_empty_position_filter(self):
        self.assert_filter_results(
            {"position": ""},
            list(
                Player.objects.values_list(
                    "pk",
                    flat=True,
                )
            ),
        )

    def test_missing_position_filter(self):
        self.assert_filter_results(
            {},
            list(
                Player.objects.values_list(
                    "pk",
                    flat=True,
                )
            ),
        )

    def test_unsupported_position_filter(self):
        self.assert_invalid_position_filter("XYZ")

    def test_legacy_forward_position_filter(self):
        self.assert_invalid_position_filter("FW")

    def test_full_position_name_filter(self):
        self.assert_invalid_position_filter("Forward")

    def test_numeric_position_filter(self):
        self.assert_invalid_position_filter("123")

    def test_whitespace_only_position_filter(self):
        self.assert_invalid_position_filter("   ")

    def test_multiple_position_values(self):
        self.assert_invalid_position_filter("GK,DEF")


class PlayerCombinedFilteringTests(TestCase):

    def setUp(self):
        PlayerPositionFilteringTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def assert_filter_results(
        self,
        params,
        expected_ids,
    ):
        PlayerClubFilteringTests.assert_filter_results(
            self,
            params,
            expected_ids,
        )

    def assert_invalid_combined_filter(
        self,
        params,
        expected_field,
    ):
        original = self.player_snapshot()

        self.client.raise_request_exception = False

        response = self.client.get(
            self.list_url,
            params,
        )

        self.assertEqual(
            response.status_code,
            400,
            response.content,
        )

        self.assertIn(
            expected_field,
            response.data,
        )

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_club_and_forward_filter(self):
        self.assert_filter_results(
            {
                "club": self.other_club.pk,
                "position": "FWD",
            },
            [self.other_player.pk],
        )

    def test_club_and_midfielder_filter(self):
        self.assert_filter_results(
            {
                "club": self.club.pk,
                "position": "MID",
            },
            [self.second_player.pk],
        )

    def test_club_and_goalkeeper_filter(self):
        self.assert_filter_results(
            {
                "club": self.other_club.pk,
                "position": "GK",
            },
            [self.goalkeeper.pk],
        )

    def test_club_and_defender_filter(self):
        self.assert_filter_results(
            {
                "club": self.other_club.pk,
                "position": "DEF",
            },
            [self.defender.pk],
        )

    def test_combined_lowercase_position_filter(self):
        self.assert_filter_results(
            {
                "club": self.other_club.pk,
                "position": "fwd",
            },
            [self.other_player.pk],
        )

    def test_combined_filters_without_matching_players(self):
        self.assert_filter_results(
            {
                "club": self.club.pk,
                "position": "GK",
            },
            [],
        )

    def test_empty_club_with_valid_position(self):
        self.assert_filter_results(
            {
                "club": self.empty_club.pk,
                "position": "FWD",
            },
            [],
        )

    def test_nonexistent_club_with_valid_position(self):
        self.assert_filter_results(
            {
                "club": 999999,
                "position": "FWD",
            },
            [],
        )

    def test_empty_club_filter_with_valid_position(self):
        self.assert_filter_results(
            {
                "club": "",
                "position": "FWD",
            },
            [
                self.player.pk,
                self.other_player.pk,
            ],
        )

    def test_valid_club_with_empty_position_filter(self):
        self.assert_filter_results(
            {
                "club": self.other_club.pk,
                "position": "",
            },
            [
                self.other_player.pk,
                self.goalkeeper.pk,
                self.defender.pk,
            ],
        )

    def test_both_filters_empty(self):
        self.assert_filter_results(
            {
                "club": "",
                "position": "",
            },
            list(
                Player.objects.values_list(
                    "pk",
                    flat=True,
                )
            ),
        )

    def test_invalid_club_with_valid_position(self):
        self.assert_invalid_combined_filter(
            {
                "club": "invalid",
                "position": "FWD",
            },
            "club",
        )

    def test_valid_club_with_invalid_position(self):
        self.assert_invalid_combined_filter(
            {
                "club": self.club.pk,
                "position": "XYZ",
            },
            "position",
        )

    def test_both_filters_invalid(self):
        self.assert_invalid_combined_filter(
            {
                "club": "invalid",
                "position": "XYZ",
            },
            "club",
        )

    def test_nonexistent_club_with_invalid_position(self):
        self.assert_invalid_combined_filter(
            {
                "club": 999999,
                "position": "XYZ",
            },
            "position",
        )

    def test_invalid_club_with_empty_position(self):
        self.assert_invalid_combined_filter(
            {
                "club": -1,
                "position": "",
            },
            "club",
        )


class PlayerDetailFilteringTests(TestCase):

    def setUp(self):
        PlayerPositionFilteringTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def filtered_url(self, **params):
        from urllib.parse import urlencode

        return (
            f"{self.detail_url}?"
            f"{urlencode(params)}"
        )

    def matching_filters(self):
        return {
            "club": self.club.pk,
            "position": "FWD",
        }

    def assert_rejected_request(
        self,
        method,
        params,
        expected_status,
        expected_field=None,
    ):
        original = self.player_snapshot()
        url = self.filtered_url(**params)

        self.client.raise_request_exception = False

        if method == "GET":
            response = self.client.get(url)

        elif method == "PATCH":
            response = self.client.patch(
                url,
                {"shirt_number": 20},
                format="json",
            )

        elif method == "PUT":
            response = self.client.put(
                url,
                self.payload.copy(),
                format="json",
            )

        elif method == "DELETE":
            response = self.client.delete(url)

        else:
            self.fail(f"Unsupported method: {method}")

        self.assertEqual(
            response.status_code,
            expected_status,
            response.content,
        )

        if expected_field:
            self.assertIn(
                expected_field,
                response.data,
            )

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_get_with_matching_filters(self):
        original = self.player_snapshot()

        response = self.client.get(
            self.filtered_url(
                **self.matching_filters()
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["id"],
            self.player.pk,
        )

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_get_with_conflicting_club_filter(self):
        self.assert_rejected_request(
            "GET",
            {"club": self.other_club.pk},
            404,
        )

    def test_get_with_conflicting_position_filter(self):
        self.assert_rejected_request(
            "GET",
            {"position": "GK"},
            404,
        )

    def test_get_with_invalid_club_filter(self):
        self.assert_rejected_request(
            "GET",
            {"club": "invalid"},
            400,
            "club",
        )

    def test_get_with_invalid_position_filter(self):
        self.assert_rejected_request(
            "GET",
            {"position": "XYZ"},
            400,
            "position",
        )

    def test_patch_with_matching_filters(self):
        expected = self.player_snapshot()

        for item in expected:
            if item["id"] == self.player.pk:
                item["shirt_number"] = 20

        response = self.client.patch(
            self.filtered_url(
                **self.matching_filters()
            ),
            {"shirt_number": 20},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.assertEqual(
            response.data["shirt_number"],
            20,
        )

        self.assertEqual(
            self.player_snapshot(),
            expected,
        )

    def test_patch_with_conflicting_club_filter(self):
        self.assert_rejected_request(
            "PATCH",
            {"club": self.other_club.pk},
            404,
        )

    def test_patch_with_conflicting_position_filter(self):
        self.assert_rejected_request(
            "PATCH",
            {"position": "GK"},
            404,
        )

    def test_patch_with_invalid_club_filter(self):
        self.assert_rejected_request(
            "PATCH",
            {"club": -1},
            400,
            "club",
        )

    def test_patch_with_invalid_position_filter(self):
        self.assert_rejected_request(
            "PATCH",
            {"position": "XYZ"},
            400,
            "position",
        )

    def test_put_with_matching_filters(self):
        original = self.player_snapshot()

        payload = {
            **self.payload,
            "shirt_number": 18,
        }

        response = self.client.put(
            self.filtered_url(
                **self.matching_filters()
            ),
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.player.refresh_from_db()

        PlayerCRUDTests.assert_player_fields(
            self,
            self.player,
            payload,
        )

        self.assertEqual(
            response.data["id"],
            self.player.pk,
        )

        expected = [
            item
            for item in original
            if item["id"] != self.player.pk
        ]

        current = [
            item
            for item in self.player_snapshot()
            if item["id"] != self.player.pk
        ]

        self.assertEqual(current, expected)

    def test_put_with_conflicting_club_filter(self):
        self.assert_rejected_request(
            "PUT",
            {"club": self.other_club.pk},
            404,
        )

    def test_put_with_conflicting_position_filter(self):
        self.assert_rejected_request(
            "PUT",
            {"position": "MID"},
            404,
        )

    def test_put_with_invalid_club_filter(self):
        self.assert_rejected_request(
            "PUT",
            {"club": "1.5"},
            400,
            "club",
        )

    def test_put_with_invalid_position_filter(self):
        self.assert_rejected_request(
            "PUT",
            {"position": "Forward"},
            400,
            "position",
        )

    def test_delete_with_matching_filters(self):
        expected = [
            item
            for item in self.player_snapshot()
            if item["id"] != self.player.pk
        ]

        response = self.client.delete(
            self.filtered_url(
                **self.matching_filters()
            )
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Player.objects.filter(
                pk=self.player.pk
            ).exists()
        )

        self.assertEqual(
            self.player_snapshot(),
            expected,
        )

    def test_delete_with_conflicting_club_filter(self):
        self.assert_rejected_request(
            "DELETE",
            {"club": self.other_club.pk},
            404,
        )

    def test_delete_with_conflicting_position_filter(self):
        self.assert_rejected_request(
            "DELETE",
            {"position": "DEF"},
            404,
        )

    def test_delete_with_invalid_club_filter(self):
        self.assert_rejected_request(
            "DELETE",
            {"club": 0},
            400,
            "club",
        )

    def test_delete_with_invalid_position_filter(self):
        self.assert_rejected_request(
            "DELETE",
            {"position": "FW"},
            400,
            "position",
        )

    def test_patch_transfer_with_original_club_filter(self):
        expected = self.player_snapshot()

        for item in expected:
            if item["id"] == self.player.pk:
                item["club_id"] = self.other_club.pk

        response = self.client.patch(
            self.filtered_url(
                club=self.club.pk,
            ),
            {"club": self.other_club.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.assertEqual(
            self.player_snapshot(),
            expected,
        )

        response = self.client.get(
            self.filtered_url(
                club=self.club.pk,
            )
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.get(
            self.filtered_url(
                club=self.other_club.pk,
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_patch_position_with_original_position_filter(self):
        expected = self.player_snapshot()

        for item in expected:
            if item["id"] == self.player.pk:
                item["position"] = "MID"

        response = self.client.patch(
            self.filtered_url(position="FWD"),
            {"position": "MID"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.assertEqual(
            self.player_snapshot(),
            expected,
        )

        response = self.client.get(
            self.filtered_url(position="FWD")
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.get(
            self.filtered_url(position="MID")
        )

        self.assertEqual(response.status_code, 200)


class PlayerModelRelationshipTests(TestCase):

    def setUp(self):
        PlayerClubFilteringTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def test_player_forward_club_relationship(self):
        self.assertEqual(
            self.player.club,
            self.club,
        )

        self.assertEqual(
            self.player.club_id,
            self.club.pk,
        )

    def test_club_reverse_player_relationship(self):
        self.assertTrue(
            self.club.players.filter(
                pk=self.player.pk,
            ).exists()
        )

    def test_multiple_players_associated_with_club(self):
        self.assertCountEqual(
            self.club.players.values_list(
                "pk",
                flat=True,
            ),
            [
                self.player.pk,
                self.second_player.pk,
            ],
        )

        self.assertEqual(
            self.club.players.count(),
            2,
        )

    def test_reverse_relationship_isolation(self):
        self.assertCountEqual(
            self.other_club.players.values_list(
                "pk",
                flat=True,
            ),
            [self.other_player.pk],
        )

        self.assertFalse(
            self.club.players.filter(
                pk=self.other_player.pk,
            ).exists()
        )

        self.assertFalse(
            self.other_club.players.filter(
                pk=self.player.pk,
            ).exists()
        )

    def test_club_without_players(self):
        self.assertEqual(
            self.empty_club.players.count(),
            0,
        )

        self.assertFalse(
            self.empty_club.players.exists()
        )

    def test_player_league_through_club(self):
        self.assertEqual(
            self.player.club.league,
            self.league,
        )

        self.assertEqual(
            self.other_player.club.league,
            self.league,
        )

    def test_league_to_player_relationship_traversal(self):
        players = Player.objects.filter(
            club__league=self.league,
        )

        self.assertCountEqual(
            players.values_list(
                "pk",
                flat=True,
            ),
            [
                self.player.pk,
                self.second_player.pk,
                self.other_player.pk,
            ],
        )

        self.assertCountEqual(
            self.league.clubs.values_list(
                "pk",
                flat=True,
            ),
            [
                self.club.pk,
                self.other_club.pk,
                self.empty_club.pk,
            ],
        )

    def test_reverse_relationship_after_orm_transfer(self):
        expected = self.player_snapshot()

        for item in expected:
            if item["id"] == self.player.pk:
                item["club_id"] = self.other_club.pk

        self.player.club = self.other_club
        self.player.save(update_fields=["club"])
        self.player.refresh_from_db()

        self.assertEqual(
            self.player.club_id,
            self.other_club.pk,
        )

        self.assertCountEqual(
            self.club.players.values_list(
                "pk",
                flat=True,
            ),
            [self.second_player.pk],
        )

        self.assertCountEqual(
            self.other_club.players.values_list(
                "pk",
                flat=True,
            ),
            [
                self.player.pk,
                self.other_player.pk,
            ],
        )

        self.assertEqual(
            self.player_snapshot(),
            expected,
        )

    def test_reverse_relationship_after_api_transfer(self):
        expected = self.player_snapshot()

        for item in expected:
            if item["id"] == self.player.pk:
                item["club_id"] = self.other_club.pk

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

        self.player.refresh_from_db()

        self.assertEqual(
            self.player.club_id,
            self.other_club.pk,
        )

        self.assertCountEqual(
            self.club.players.values_list(
                "pk",
                flat=True,
            ),
            [self.second_player.pk],
        )

        self.assertCountEqual(
            self.other_club.players.values_list(
                "pk",
                flat=True,
            ),
            [
                self.player.pk,
                self.other_player.pk,
            ],
        )

        self.assertEqual(
            self.player_snapshot(),
            expected,
        )

    def test_player_string_representation(self):
        self.assertEqual(
            str(self.player),
            "Cristiano Ronaldo",
        )

        self.assertEqual(
            str(self.second_player),
            "Bruno Fernandes",
        )

        self.assertEqual(
            str(self.other_player),
            "Mohamed Salah",
        )


class PlayerClubCascadeTests(TestCase):

    def setUp(self):
        from django.urls import reverse

        PlayerClubFilteringTests.setUp(self)

        self.club_detail_url = reverse(
            "club-detail",
            args=[self.club.pk],
        )

        self.missing_club_url = reverse(
            "club-detail",
            args=[999999],
        )

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def database_snapshot(self):
        return {
            "players": self.player_snapshot(),
            "clubs": list(
                Club.objects.order_by("pk").values()
            ),
            "leagues": list(
                League.objects.order_by("pk").values()
            ),
        }

    def assert_club_cascade(
        self,
        club,
        use_api=False,
    ):
        from django.urls import reverse

        original = self.database_snapshot()
        club_id = club.pk

        deleted_player_ids = list(
            Player.objects.filter(
                club_id=club_id
            ).values_list("pk", flat=True)
        )

        expected = {
            "players": [
                item
                for item in original["players"]
                if item["club_id"] != club_id
            ],
            "clubs": [
                item
                for item in original["clubs"]
                if item["id"] != club_id
            ],
            "leagues": original["leagues"],
        }

        if use_api:
            response = self.client.delete(
                reverse(
                    "club-detail",
                    args=[club_id],
                )
            )

            self.assertEqual(
                response.status_code,
                204,
                response.content,
            )

        else:
            club.delete()

        self.assertFalse(
            Club.objects.filter(
                pk=club_id
            ).exists()
        )

        self.assertFalse(
            Player.objects.filter(
                pk__in=deleted_player_ids
            ).exists()
        )

        self.assertEqual(
            self.database_snapshot(),
            expected,
        )

    def test_delete_club_with_one_player(self):
        self.assertEqual(
            self.other_club.players.count(),
            1,
        )

        self.assert_club_cascade(
            self.other_club
        )

    def test_delete_club_with_multiple_players(self):
        self.assertEqual(
            self.club.players.count(),
            2,
        )

        self.assert_club_cascade(
            self.club
        )

    def test_delete_club_without_players(self):
        original = self.player_snapshot()

        self.assert_club_cascade(
            self.empty_club
        )

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_delete_unrelated_club(self):
        original = self.player_snapshot()

        unrelated_club = Club.objects.create(
            name="Arsenal",
            short_name="Arsenal",
            league=self.league,
            city="London",
            founded=1886,
            stadium_name="Emirates Stadium",
        )

        self.assert_club_cascade(
            unrelated_club
        )

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_delete_club_through_api(self):
        self.assert_club_cascade(
            self.club,
            use_api=True,
        )

    def test_retrieve_cascaded_player(self):
        self.assert_club_cascade(
            self.club
        )

        response = self.client.get(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            404,
        )

    def test_list_players_after_club_deletion(self):
        self.assert_club_cascade(
            self.club
        )

        response = self.client.get(
            self.list_url
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertCountEqual(
            [
                item["id"]
                for item in response.data
            ],
            [self.other_player.pk],
        )

    def test_filter_by_deleted_club(self):
        club_id = self.club.pk

        self.assert_club_cascade(
            self.club
        )

        response = self.client.get(
            self.list_url,
            {"club": club_id},
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            response.data,
            [],
        )

    def test_delete_club_preserves_league(self):
        original_leagues = list(
            League.objects.order_by("pk").values()
        )

        self.assert_club_cascade(
            self.club
        )

        self.assertTrue(
            League.objects.filter(
                pk=self.league.pk
            ).exists()
        )

        self.assertEqual(
            list(
                League.objects.order_by("pk").values()
            ),
            original_leagues,
        )

    def test_delete_club_after_player_transfer(self):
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

        self.player.refresh_from_db()

        self.assertEqual(
            self.player.club_id,
            self.other_club.pk,
        )

        self.assert_club_cascade(
            self.club
        )

        self.assertTrue(
            Player.objects.filter(
                pk=self.player.pk,
                club=self.other_club,
            ).exists()
        )

        self.assertFalse(
            Player.objects.filter(
                pk=self.second_player.pk
            ).exists()
        )

    def test_delete_multiple_clubs(self):
        original = self.database_snapshot()

        club_ids = [
            self.club.pk,
            self.other_club.pk,
        ]

        Club.objects.filter(
            pk__in=club_ids
        ).delete()

        self.assertEqual(
            Player.objects.count(),
            0,
        )

        self.assertEqual(
            self.database_snapshot(),
            {
                "players": [],
                "clubs": [
                    item
                    for item in original["clubs"]
                    if item["id"] not in club_ids
                ],
                "leagues": original["leagues"],
            },
        )

    def test_delete_nonexistent_club_through_api(self):
        original = self.database_snapshot()

        response = self.client.delete(
            self.missing_club_url
        )

        self.assertEqual(
            response.status_code,
            404,
        )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )


class PlayerCrossApplicationDeletionTests(TestCase):

    def setUp(self):
        from django.urls import reverse

        PlayerClubFilteringTests.setUp(self)

        self.foreign_league = League.objects.create(
            name="La Liga",
            country="Spain",
            code="LL",
        )

        self.foreign_club = Club.objects.create(
            name="Real Madrid",
            short_name="Real Madrid",
            league=self.foreign_league,
            city="Madrid",
            founded=1902,
            stadium_name="Santiago Bernabeu",
        )

        self.foreign_player = Player.objects.create(
            first_name="Jude",
            last_name="Bellingham",
            date_of_birth=date(2003, 6, 29),
            nationality="English",
            club=self.foreign_club,
            position="MID",
            shirt_number=5,
        )

        self.league_detail_url = reverse(
            "league-detail",
            args=[self.league.pk],
        )

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def database_snapshot(self):
        return PlayerClubCascadeTests.database_snapshot(
            self
        )

    def assert_league_cascade(
        self,
        league,
        use_api=False,
    ):
        from django.urls import reverse

        original = self.database_snapshot()
        league_id = league.pk

        club_ids = list(
            Club.objects.filter(
                league_id=league_id
            ).values_list("pk", flat=True)
        )

        expected = {
            "players": [
                item
                for item in original["players"]
                if item["club_id"] not in club_ids
            ],
            "clubs": [
                item
                for item in original["clubs"]
                if item["id"] not in club_ids
            ],
            "leagues": [
                item
                for item in original["leagues"]
                if item["id"] != league_id
            ],
        }

        if use_api:
            response = self.client.delete(
                reverse(
                    "league-detail",
                    args=[league_id],
                )
            )

            self.assertEqual(
                response.status_code,
                204,
                response.content,
            )

        else:
            league.delete()

        self.assertEqual(
            self.database_snapshot(),
            expected,
        )

    def test_league_deletion_through_orm(self):
        self.assert_league_cascade(
            self.league
        )

    def test_league_deletion_through_api(self):
        self.assert_league_cascade(
            self.league,
            use_api=True,
        )

    def test_unrelated_league_deletion(self):
        original = self.player_snapshot()

        unrelated_league = League.objects.create(
            name="Bundesliga",
            country="Germany",
            code="BL",
        )

        self.assert_league_cascade(
            unrelated_league
        )

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_cross_league_deletion_isolation(self):
        self.assert_league_cascade(
            self.foreign_league
        )

        self.assertCountEqual(
            Player.objects.values_list(
                "pk",
                flat=True,
            ),
            [
                self.player.pk,
                self.second_player.pk,
                self.other_player.pk,
            ],
        )

    def test_retrieve_indirectly_deleted_player(self):
        self.assert_league_cascade(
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

    def test_cross_league_player_transfer(self):
        response = self.client.patch(
            self.detail_url,
            {"club": self.foreign_club.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.player.refresh_from_db()

        self.assertEqual(
            self.player.club_id,
            self.foreign_club.pk,
        )

        self.assert_league_cascade(
            self.league
        )

        self.assertCountEqual(
            self.foreign_club.players.values_list(
                "pk",
                flat=True,
            ),
            [
                self.player.pk,
                self.foreign_player.pk,
            ],
        )

    def test_club_league_reassignment(self):
        self.club.league = self.foreign_league
        self.club.save(update_fields=["league"])

        self.assert_league_cascade(
            self.league
        )

        self.club.refresh_from_db()

        self.assertEqual(
            self.club.league_id,
            self.foreign_league.pk,
        )

        self.assertCountEqual(
            self.club.players.values_list(
                "pk",
                flat=True,
            ),
            [
                self.player.pk,
                self.second_player.pk,
            ],
        )

    def test_delete_player_after_cross_league_transfer(self):
        response = self.client.patch(
            self.detail_url,
            {"club": self.foreign_club.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        self.player.refresh_from_db()

        self.assertEqual(
            self.player.club_id,
            self.foreign_club.pk,
        )

        PlayerDeletionRelationshipTests.assert_player_deletion(
            self,
            self.player,
            use_api=True,
        )

        self.assertTrue(
            League.objects.filter(
                pk=self.league.pk
            ).exists()
        )

        self.assertTrue(
            League.objects.filter(
                pk=self.foreign_league.pk
            ).exists()
        )

    def create_protected_knockout_tie(self):
        from competitions.models import (
            Competition,
            Season,
            KnockoutRound,
            KnockoutTie,
        )

        competition = Competition.objects.create(
            name="UEFA Champions League",
            confederation="UEFA",
            competition_type="CONTINENTAL_CUP",
        )

        season = Season.objects.create(
            competition=competition,
            name="2026/27",
            start_date=date(2026, 7, 1),
            end_date=date(2027, 6, 30),
        )

        knockout_round = KnockoutRound.objects.create(
            season=season,
            name="ROUND_OF_16",
            order=1,
            tie_format="SINGLE_LEG",
        )

        return KnockoutTie.objects.create(
            knockout_round=knockout_round,
            home_club=self.club,
            away_club=self.foreign_club,
        )

    def protected_database_snapshot(self):
        from competitions.models import (
            Competition,
            Season,
            KnockoutRound,
            KnockoutTie,
        )

        snapshot = self.database_snapshot()

        snapshot.update({
            "competitions": list(
                Competition.objects.order_by("pk").values()
            ),
            "seasons": list(
                Season.objects.order_by("pk").values()
            ),
            "rounds": list(
                KnockoutRound.objects.order_by("pk").values()
            ),
            "ties": list(
                KnockoutTie.objects.order_by("pk").values()
            ),
        })

        return snapshot

    def test_protected_knockout_club_deletion(self):
        from django.db.models.deletion import ProtectedError

        self.create_protected_knockout_tie()

        original = self.protected_database_snapshot()

        with self.assertRaises(ProtectedError):
            self.club.delete()

        self.assertEqual(
            self.protected_database_snapshot(),
            original,
        )

    def test_protected_knockout_league_deletion(self):
        from django.db.models.deletion import ProtectedError

        self.create_protected_knockout_tie()

        original = self.protected_database_snapshot()

        with self.assertRaises(ProtectedError):
            self.league.delete()

        self.assertEqual(
            self.protected_database_snapshot(),
            original,
        )


class PlayerDeletionRelationshipTests(TestCase):

    def setUp(self):
        PlayerClubFilteringTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def database_snapshot(self):
        return PlayerClubCascadeTests.database_snapshot(self)

    def assert_player_deletion(self, player, use_api=False):
        from django.urls import reverse

        original = self.database_snapshot()
        player_id = player.pk

        expected = {
            "players": [
                item
                for item in original["players"]
                if item["id"] != player_id
            ],
            "clubs": original["clubs"],
            "leagues": original["leagues"],
        }

        if use_api:
            response = self.client.delete(
                reverse("player-detail", args=[player_id])
            )

            self.assertEqual(
                response.status_code,
                204,
                response.content,
            )
        else:
            player.delete()

        self.assertFalse(
            Player.objects.filter(pk=player_id).exists()
        )

        self.assertEqual(
            self.database_snapshot(),
            expected,
        )

    def test_orm_player_deletion(self):
        self.assert_player_deletion(self.player)

    def test_api_player_deletion(self):
        self.assert_player_deletion(
            self.player,
            use_api=True,
        )

    def test_player_deletion_preserves_club(self):
        self.assert_player_deletion(self.player)

        self.assertTrue(
            Club.objects.filter(pk=self.club.pk).exists()
        )

    def test_player_deletion_preserves_league(self):
        self.assert_player_deletion(self.player)

        self.assertTrue(
            League.objects.filter(pk=self.league.pk).exists()
        )

    def test_player_deletion_preserves_teammates(self):
        self.assert_player_deletion(self.player)

        self.assertTrue(
            Player.objects.filter(
                pk=self.second_player.pk,
                club=self.club,
            ).exists()
        )

    def test_player_deletion_preserves_unrelated_players(self):
        self.assert_player_deletion(self.player)

        self.assertTrue(
            Player.objects.filter(
                pk=self.other_player.pk,
                club=self.other_club,
            ).exists()
        )

    def test_delete_last_player_preserves_empty_club(self):
        self.assertEqual(
            self.other_club.players.count(),
            1,
        )

        self.assert_player_deletion(
            self.other_player,
            use_api=True,
        )

        self.assertTrue(
            Club.objects.filter(
                pk=self.other_club.pk
            ).exists()
        )

        self.assertEqual(
            self.other_club.players.count(),
            0,
        )

    def test_delete_multiple_players_preserves_parents(self):
        original = self.database_snapshot()

        player_ids = [
            self.player.pk,
            self.second_player.pk,
        ]

        Player.objects.filter(
            pk__in=player_ids
        ).delete()

        self.assertEqual(
            self.database_snapshot(),
            {
                "players": [
                    item
                    for item in original["players"]
                    if item["id"] not in player_ids
                ],
                "clubs": original["clubs"],
                "leagues": original["leagues"],
            },
        )

        self.assertEqual(
            self.club.players.count(),
            0,
        )

    def test_delete_all_players_preserves_parents(self):
        original = self.database_snapshot()

        Player.objects.all().delete()

        self.assertEqual(
            self.database_snapshot(),
            {
                "players": [],
                "clubs": original["clubs"],
                "leagues": original["leagues"],
            },
        )

    def test_reverse_relationship_after_player_deletion(self):
        self.assert_player_deletion(self.player)

        self.assertCountEqual(
            self.club.players.values_list(
                "pk", flat=True
            ),
            [self.second_player.pk],
        )

        self.assertCountEqual(
            self.other_club.players.values_list(
                "pk", flat=True
            ),
            [self.other_player.pk],
        )

    def test_retrieve_deleted_player(self):
        self.assert_player_deletion(
            self.player,
            use_api=True,
        )

        original = self.database_snapshot()

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_repeated_player_deletion(self):
        self.assert_player_deletion(
            self.player,
            use_api=True,
        )

        original = self.database_snapshot()

        response = self.client.delete(self.detail_url)

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )


class PlayerDatabaseConstraintTests(TestCase):

    def setUp(self):
        PlayerCRUDTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def create_player(self, **overrides):
        payload = {
            "first_name": "Mohamed",
            "last_name": "Salah",
            "date_of_birth": date(1992, 6, 15),
            "nationality": "Egyptian",
            "club_id": self.club.pk,
            "position": "FWD",
            "shirt_number": 11,
        }

        payload.update(overrides)

        return Player.objects.create(**payload)

    def assert_database_rejection(
        self,
        operation,
        exception_type,
        expected_constraint=None,
    ):
        from django.db import connection, transaction

        original = self.player_snapshot()

        with self.assertRaises(exception_type) as error:
            with transaction.atomic():
                operation()

                # Force deferred foreign key constraints
                # to be checked inside the transaction.
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SET CONSTRAINTS ALL IMMEDIATE"
                    )

        if expected_constraint:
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
                expected_constraint,
            )

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_negative_shirt_number_creation(self):
        from django.db import IntegrityError

        self.assert_database_rejection(
            lambda: self.create_player(
                shirt_number=-1
            ),
            IntegrityError,
            "players_player_shirt_number_check",
        )

    def test_negative_shirt_number_update(self):
        from django.db import IntegrityError

        self.assert_database_rejection(
            lambda: Player.objects.filter(
                pk=self.player.pk
            ).update(shirt_number=-10),
            IntegrityError,
            "players_player_shirt_number_check",
        )

    def test_zero_shirt_number_database_behaviour(self):
        player = self.create_player(
            shirt_number=0
        )

        player.refresh_from_db()

        self.assertEqual(
            player.shirt_number,
            0,
        )

    def test_null_shirt_number_database_behaviour(self):
        player = self.create_player(
            shirt_number=None
        )

        player.refresh_from_db()

        self.assertIsNone(
            player.shirt_number
        )

    def test_maximum_supported_shirt_number(self):
        player = self.create_player(
            shirt_number=2147483647
        )

        player.refresh_from_db()

        self.assertEqual(
            player.shirt_number,
            2147483647,
        )

    def test_shirt_number_database_overflow(self):
        from django.db import DataError

        self.assert_database_rejection(
            lambda: self.create_player(
                shirt_number=2147483648
            ),
            DataError,
        )

    def test_null_club_database_constraint(self):
        from django.db import IntegrityError

        self.assert_database_rejection(
            lambda: self.create_player(
                club_id=None
            ),
            IntegrityError,
        )

    def test_nonexistent_club_database_constraint(self):
        from django.db import IntegrityError

        missing_club_id = 999999

        self.assertFalse(
            Club.objects.filter(
                pk=missing_club_id
            ).exists()
        )

        self.assert_database_rejection(
            lambda: self.create_player(
                club_id=missing_club_id
            ),
            IntegrityError,
            "players_player_club_id_3ecbf0aa_fk_clubs_club_id",
        )

    def test_duplicate_primary_key_constraint(self):
        from django.db import IntegrityError

        self.assert_database_rejection(
            lambda: self.create_player(
                id=self.player.pk
            ),
            IntegrityError,
            "players_player_pkey",
        )

    def test_duplicate_shirt_number_database_behaviour(self):
        first = self.create_player(
            shirt_number=11
        )

        second = self.create_player(
            first_name="Another",
            last_name="Player",
            shirt_number=11,
        )

        self.assertNotEqual(
            first.pk,
            second.pk,
        )

        self.assertEqual(
            Player.objects.filter(
                club=self.club,
                shirt_number=11,
            ).count(),
            2,
        )

    def test_duplicate_player_profile_database_behaviour(self):
        original_count = Player.objects.count()

        first = self.create_player()
        second = self.create_player()

        self.assertNotEqual(
            first.pk,
            second.pk,
        )

        self.assertEqual(
            Player.objects.count(),
            original_count + 2,
        )

        self.assertEqual(
            Player.objects.filter(
                first_name="Mohamed",
                last_name="Salah",
                date_of_birth=date(1992, 6, 15),
                club=self.club,
            ).count(),
            2,
        )

    def test_database_recovery_after_rejected_write(self):
        from django.db import IntegrityError

        original_count = Player.objects.count()

        self.assert_database_rejection(
            lambda: self.create_player(
                shirt_number=-1
            ),
            IntegrityError,
            "players_player_shirt_number_check",
        )

        player = self.create_player(
            shirt_number=11
        )

        player.refresh_from_db()

        self.assertEqual(
            player.shirt_number,
            11,
        )

        self.assertEqual(
            Player.objects.count(),
            original_count + 1,
        )


class PlayerValidationConsistencyTests(TestCase):

    def setUp(self):
        PlayerCRUDTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def build_player(self, **overrides):
        payload = {
            "first_name": "Mohamed",
            "last_name": "Salah",
            "date_of_birth": date(1992, 6, 15),
            "nationality": "Egyptian",
            "club_id": self.club.pk,
            "position": "FWD",
            "shirt_number": 11,
        }

        payload.update(overrides)

        return Player(**payload)

    def assert_model_rejection(self, field, **overrides):
        from django.core.exceptions import ValidationError

        original = self.player_snapshot()
        player = self.build_player(**overrides)

        with self.assertRaises(ValidationError) as error:
            player.full_clean()

        self.assertIn(
            field,
            error.exception.message_dict,
        )

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def assert_serializer_rejection(self, field, **overrides):
        from players.serializers import PlayerSerializer

        original = self.player_snapshot()

        payload = self.payload.copy()
        payload.update(overrides)

        serializer = PlayerSerializer(data=payload)

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            field,
            serializer.errors,
        )

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def assert_direct_orm_acceptance(
        self,
        field,
        value,
    ):
        original = self.player_snapshot()

        player = self.build_player(
            **{field: value}
        )

        player.save()
        player.refresh_from_db()

        self.assertEqual(
            getattr(player, field),
            value,
        )

        self.assertEqual(
            Player.objects.count(),
            len(original) + 1,
        )

        self.assertEqual(
            list(
                Player.objects.exclude(
                    pk=player.pk
                ).order_by("pk").values()
            ),
            original,
        )

    def future_date(self):
        from datetime import timedelta
        from django.utils import timezone

        return timezone.localdate() + timedelta(days=1)

    def test_valid_player_model(self):
        original = self.player_snapshot()

        player = self.build_player()
        player.full_clean()

        self.assertIsNone(player.pk)

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_valid_player_serializer(self):
        from players.serializers import PlayerSerializer

        original = self.player_snapshot()

        serializer = PlayerSerializer(
            data=self.payload.copy()
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_invalid_position_model_validation(self):
        self.assert_model_rejection(
            "position",
            position="XYZ",
        )

    def test_invalid_position_serializer_validation(self):
        self.assert_serializer_rejection(
            "position",
            position="XYZ",
        )

    def test_invalid_position_direct_orm_behaviour(self):
        self.assert_direct_orm_acceptance(
            "position",
            "XYZ",
        )

    def test_future_date_model_validation_behaviour(self):
        original = self.player_snapshot()

        player = self.build_player(
            date_of_birth=self.future_date()
        )

        player.full_clean()

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_future_date_serializer_validation(self):
        self.assert_serializer_rejection(
            "date_of_birth",
            date_of_birth=self.future_date().isoformat(),
        )

    def test_future_date_direct_orm_behaviour(self):
        self.assert_direct_orm_acceptance(
            "date_of_birth",
            self.future_date(),
        )

    def test_empty_name_model_validation(self):
        self.assert_model_rejection(
            "first_name",
            first_name="",
        )

    def test_empty_name_serializer_validation(self):
        self.assert_serializer_rejection(
            "first_name",
            first_name="",
        )

    def test_empty_name_direct_orm_behaviour(self):
        self.assert_direct_orm_acceptance(
            "first_name",
            "",
        )

    def test_whitespace_name_model_validation_behaviour(self):
        original = self.player_snapshot()

        player = self.build_player(
            first_name="   "
        )

        player.full_clean()

        self.assertEqual(
            self.player_snapshot(),
            original,
        )

    def test_whitespace_name_serializer_validation(self):
        self.assert_serializer_rejection(
            "first_name",
            first_name="   ",
        )

    def test_negative_shirt_number_model_validation(self):
        self.assert_model_rejection(
            "shirt_number",
            shirt_number=-1,
        )

    def test_nonexistent_club_model_validation(self):
        self.assertFalse(
            Club.objects.filter(
                pk=999999
            ).exists()
        )

        self.assert_model_rejection(
            "club",
            club_id=999999,
        )

    def test_excessive_name_length_model_validation(self):
        self.assert_model_rejection(
            "first_name",
            first_name="A" * 51,
        )


class PlayerBulkOperationTests(TestCase):

    def setUp(self):
        PlayerClubFilteringTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def database_snapshot(self):
        return PlayerClubCascadeTests.database_snapshot(self)

    def build_player(self, **overrides):
        return PlayerValidationConsistencyTests.build_player(
            self, **overrides
        )

    def future_date(self):
        return PlayerValidationConsistencyTests.future_date(self)

    def assert_bulk_rejection(self, operation):
        from django.db import IntegrityError, connection, transaction

        original = self.database_snapshot()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                operation()

                with connection.cursor() as cursor:
                    cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")

        self.assertEqual(self.database_snapshot(), original)

    def assert_bulk_creation(self, players):
        original = self.database_snapshot()

        created = Player.objects.bulk_create(players)
        created_ids = [player.pk for player in created]

        self.assertEqual(len(created), len(players))
        self.assertEqual(len(set(created_ids)), len(players))
        self.assertEqual(
            Player.objects.count(),
            len(original["players"]) + len(players),
        )

        current = self.database_snapshot()

        self.assertEqual(
            [
                item for item in current["players"]
                if item["id"] not in created_ids
            ],
            original["players"],
        )

        self.assertEqual(current["clubs"], original["clubs"])
        self.assertEqual(current["leagues"], original["leagues"])

        return [
            Player.objects.get(pk=player.pk)
            for player in created
        ]

    def assert_bulk_field_update(self, updates, field):
        expected = self.database_snapshot()

        players = []
        expected_values = {}

        for player, value in updates:
            setattr(player, field, value)
            players.append(player)
            expected_values[player.pk] = value

        updated_count = Player.objects.bulk_update(
            players, [field]
        )

        self.assertEqual(updated_count, len(players))

        for item in expected["players"]:
            if item["id"] in expected_values:
                item[field] = expected_values[item["id"]]

        self.assertEqual(self.database_snapshot(), expected)

    def assert_queryset_update(self, field, value):
        expected = self.database_snapshot()

        player_ids = [
            self.player.pk,
            self.second_player.pk,
        ]

        updated_count = Player.objects.filter(
            pk__in=player_ids
        ).update(**{field: value})

        self.assertEqual(updated_count, 2)

        for item in expected["players"]:
            if item["id"] in player_ids:
                item[field] = value

        self.assertEqual(self.database_snapshot(), expected)

    def test_bulk_create_valid_players(self):
        created = self.assert_bulk_creation([
            self.build_player(
                first_name="Erling",
                last_name="Haaland",
                shirt_number=9,
            ),
            self.build_player(
                first_name="Kevin",
                last_name="De Bruyne",
                position="MID",
                shirt_number=17,
            ),
        ])

        self.assertEqual(created[0].first_name, "Erling")
        self.assertEqual(created[0].shirt_number, 9)
        self.assertEqual(created[1].position, "MID")
        self.assertEqual(created[1].shirt_number, 17)

    def test_bulk_create_invalid_position(self):
        created = self.assert_bulk_creation([
            self.build_player(position="XYZ"),
        ])

        self.assertEqual(created[0].position, "XYZ")

    def test_bulk_create_future_date_of_birth(self):
        future_date = self.future_date()

        created = self.assert_bulk_creation([
            self.build_player(date_of_birth=future_date),
        ])

        self.assertEqual(created[0].date_of_birth, future_date)

    def test_bulk_create_empty_name(self):
        created = self.assert_bulk_creation([
            self.build_player(first_name=""),
        ])

        self.assertEqual(created[0].first_name, "")

    def test_bulk_create_negative_shirt_number(self):
        self.assert_bulk_rejection(
            lambda: Player.objects.bulk_create([
                self.build_player(
                    first_name="Valid",
                    shirt_number=10,
                ),
                self.build_player(
                    first_name="Invalid",
                    shirt_number=-1,
                ),
            ], batch_size=1)
        )

    def test_bulk_create_nonexistent_club(self):
        self.assertFalse(
            Club.objects.filter(pk=999999).exists()
        )

        self.assert_bulk_rejection(
            lambda: Player.objects.bulk_create([
                self.build_player(first_name="Valid"),
                self.build_player(club_id=999999),
            ], batch_size=1)
        )

    def test_bulk_create_duplicate_profiles(self):
        created = self.assert_bulk_creation([
            self.build_player(
                first_name="Duplicate",
                last_name="Player",
            ),
            self.build_player(
                first_name="Duplicate",
                last_name="Player",
            ),
        ])

        self.assertNotEqual(created[0].pk, created[1].pk)

        self.assertEqual(
            Player.objects.filter(
                first_name="Duplicate",
                last_name="Player",
                club=self.club,
            ).count(),
            2,
        )

    def test_bulk_update_valid_shirt_numbers(self):
        self.assert_bulk_field_update(
            [
                (self.player, 7),
                (self.second_player, 18),
            ],
            "shirt_number",
        )

    def test_bulk_update_invalid_position(self):
        self.assert_bulk_field_update(
            [
                (self.player, "XYZ"),
                (self.second_player, "ABC"),
            ],
            "position",
        )

    def test_bulk_update_negative_shirt_number(self):
        self.player.shirt_number = 20
        self.second_player.shirt_number = -5

        self.assert_bulk_rejection(
            lambda: Player.objects.bulk_update(
                [self.player, self.second_player],
                ["shirt_number"],
                batch_size=1,
            )
        )

    def test_bulk_transfer_to_another_club(self):
        expected = self.database_snapshot()

        self.player.club = self.other_club
        self.second_player.club = self.other_club

        updated_count = Player.objects.bulk_update(
            [self.player, self.second_player],
            ["club"],
        )

        self.assertEqual(updated_count, 2)

        player_ids = [
            self.player.pk,
            self.second_player.pk,
        ]

        for item in expected["players"]:
            if item["id"] in player_ids:
                item["club_id"] = self.other_club.pk

        self.assertEqual(self.database_snapshot(), expected)

        self.assertEqual(self.club.players.count(), 0)

        self.assertCountEqual(
            self.other_club.players.values_list(
                "pk", flat=True
            ),
            [
                self.player.pk,
                self.second_player.pk,
                self.other_player.pk,
            ],
        )

    def test_bulk_update_nonexistent_club(self):
        self.assertFalse(
            Club.objects.filter(pk=999999).exists()
        )

        self.player.club_id = self.other_club.pk
        self.second_player.club_id = 999999

        self.assert_bulk_rejection(
            lambda: Player.objects.bulk_update(
                [self.player, self.second_player],
                ["club"],
                batch_size=1,
            )
        )

    def test_queryset_update_future_date_of_birth(self):
        self.assert_queryset_update(
            "date_of_birth",
            self.future_date(),
        )

    def test_queryset_update_invalid_position(self):
        self.assert_queryset_update(
            "position",
            "XYZ",
        )

    def test_queryset_update_negative_shirt_number(self):
        self.assert_bulk_rejection(
            lambda: Player.objects.filter(
                pk__in=[
                    self.player.pk,
                    self.second_player.pk,
                ]
            ).update(shirt_number=-1)
        )

    def test_queryset_update_null_club(self):
        self.assert_bulk_rejection(
            lambda: Player.objects.filter(
                pk__in=[
                    self.player.pk,
                    self.second_player.pk,
                ]
            ).update(club_id=None)
        )


class PlayerTransactionAtomicityTests(TestCase):

    def setUp(self):
        PlayerClubFilteringTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def database_snapshot(self):
        return PlayerClubCascadeTests.database_snapshot(self)

    def build_player(self, **overrides):
        return PlayerValidationConsistencyTests.build_player(
            self, **overrides
        )

    def assert_transaction_rollback(self, operation):
        from django.db import transaction

        original = self.database_snapshot()

        with self.assertRaisesRegex(
            RuntimeError,
            "Simulated transaction failure",
        ):
            with transaction.atomic():
                operation()

                self.assertNotEqual(
                    self.database_snapshot(),
                    original,
                )

                raise RuntimeError(
                    "Simulated transaction failure"
                )

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_successful_player_creation(self):
        from django.db import transaction

        original = self.database_snapshot()

        with transaction.atomic():
            player = self.build_player(
                first_name="New",
                last_name="Player",
            )
            player.save()

        current = self.database_snapshot()

        self.assertTrue(
            Player.objects.filter(pk=player.pk).exists()
        )

        self.assertEqual(
            len(current["players"]),
            len(original["players"]) + 1,
        )

        self.assertEqual(
            [
                item for item in current["players"]
                if item["id"] != player.pk
            ],
            original["players"],
        )

        self.assertEqual(
            current["clubs"], original["clubs"]
        )

        self.assertEqual(
            current["leagues"], original["leagues"]
        )

    def test_rollback_after_player_creation(self):
        self.assert_transaction_rollback(
            lambda: self.build_player(
                first_name="Temporary"
            ).save()
        )

    def test_rollback_after_player_update(self):
        self.assert_transaction_rollback(
            lambda: Player.objects.filter(
                pk=self.player.pk
            ).update(shirt_number=20)
        )

    def test_rollback_after_player_transfer(self):
        player_id = self.player.pk
        original_club_id = self.club.pk

        self.assert_transaction_rollback(
            lambda: Player.objects.filter(
                pk=player_id
            ).update(club_id=self.other_club.pk)
        )

        self.player.refresh_from_db()

        self.assertEqual(
            self.player.club_id,
            original_club_id,
        )

    def test_rollback_after_player_deletion(self):
        player_id = self.player.pk

        self.assert_transaction_rollback(
            lambda: Player.objects.filter(
                pk=player_id
            ).delete()
        )

        self.assertTrue(
            Player.objects.filter(
                pk=player_id
            ).exists()
        )

    def test_rollback_after_bulk_creation(self):
        self.assert_transaction_rollback(
            lambda: Player.objects.bulk_create([
                self.build_player(
                    first_name="Temporary One"
                ),
                self.build_player(
                    first_name="Temporary Two"
                ),
            ])
        )

    def test_rollback_after_bulk_update(self):
        self.player.shirt_number = 20
        self.second_player.shirt_number = 21

        self.assert_transaction_rollback(
            lambda: Player.objects.bulk_update(
                [
                    self.player,
                    self.second_player,
                ],
                ["shirt_number"],
            )
        )

    def test_rollback_after_club_cascade(self):
        club_id = self.club.pk

        player_ids = list(
            self.club.players.values_list(
                "pk", flat=True
            )
        )

        self.assert_transaction_rollback(
            lambda: Club.objects.filter(
                pk=club_id
            ).delete()
        )

        self.assertTrue(
            Club.objects.filter(
                pk=club_id
            ).exists()
        )

        self.assertCountEqual(
            Player.objects.filter(
                club_id=club_id
            ).values_list("pk", flat=True),
            player_ids,
        )

    def test_rollback_after_league_cascade(self):
        league_id = self.league.pk

        self.assert_transaction_rollback(
            lambda: League.objects.filter(
                pk=league_id
            ).delete()
        )

        self.assertTrue(
            League.objects.filter(
                pk=league_id
            ).exists()
        )

    def test_constraint_failure_rolls_back_valid_write(self):
        from django.db import IntegrityError, transaction

        original = self.database_snapshot()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                valid_player = self.build_player(
                    first_name="Valid",
                    shirt_number=10,
                )

                valid_player.save()

                self.assertTrue(
                    Player.objects.filter(
                        pk=valid_player.pk
                    ).exists()
                )

                self.build_player(
                    first_name="Invalid",
                    shirt_number=-1,
                ).save()

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_nested_transaction_savepoint_rollback(self):
        from django.db import transaction

        original = self.database_snapshot()

        with transaction.atomic():
            outer_player = self.build_player(
                first_name="Outer"
            )
            outer_player.save()

            outer_snapshot = self.database_snapshot()

            with self.assertRaisesRegex(
                RuntimeError,
                "Nested failure",
            ):
                with transaction.atomic():
                    inner_player = self.build_player(
                        first_name="Inner"
                    )
                    inner_player.save()

                    self.assertTrue(
                        Player.objects.filter(
                            pk=inner_player.pk
                        ).exists()
                    )

                    raise RuntimeError("Nested failure")

            self.assertEqual(
                self.database_snapshot(),
                outer_snapshot,
            )

        current = self.database_snapshot()

        self.assertEqual(
            len(current["players"]),
            len(original["players"]) + 1,
        )

        self.assertTrue(
            Player.objects.filter(
                pk=outer_player.pk
            ).exists()
        )

        self.assertFalse(
            Player.objects.filter(
                first_name="Inner"
            ).exists()
        )

        self.assertEqual(current, outer_snapshot)

    def test_successful_write_after_rollback(self):
        from django.db import transaction

        original = self.database_snapshot()

        self.assert_transaction_rollback(
            lambda: self.build_player(
                first_name="Rolled Back"
            ).save()
        )

        with transaction.atomic():
            player = self.build_player(
                first_name="Recovered",
                shirt_number=15,
            )
            player.save()

        player.refresh_from_db()

        self.assertEqual(player.shirt_number, 15)

        current = self.database_snapshot()

        self.assertEqual(
            len(current["players"]),
            len(original["players"]) + 1,
        )

        self.assertEqual(
            [
                item for item in current["players"]
                if item["id"] != player.pk
            ],
            original["players"],
        )

        self.assertEqual(
            current["clubs"], original["clubs"]
        )

        self.assertEqual(
            current["leagues"], original["leagues"]
        )


from django.test import TransactionTestCase


class PlayerConcurrentCreationTests(TransactionTestCase):

    def setUp(self):
        PlayerClubFilteringTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def database_snapshot(self):
        return PlayerClubCascadeTests.database_snapshot(self)

    def future_date(self):
        return PlayerValidationConsistencyTests.future_date(self)

    def build_payload(self, **overrides):
        payload = self.payload.copy()
        payload.update(overrides)
        return payload

    def run_concurrent_requests(self, payloads):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import connections, close_old_connections
        from rest_framework.test import APIClient

        barrier = Barrier(len(payloads), timeout=10)

        def worker(payload):
            close_old_connections()

            try:
                client = APIClient()

                barrier.wait()

                response = client.post(
                    self.list_url,
                    payload,
                    format="json",
                )

                return {
                    "status": response.status_code,
                    "data": response.data,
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

    def assert_concurrent_creation(
        self,
        payloads,
        expected_statuses,
    ):
        original = self.database_snapshot()

        results = self.run_concurrent_requests(
            payloads
        )

        self.assertEqual(
            [result["status"] for result in results],
            expected_statuses,
            results,
        )

        created_ids = []

        for payload, result in zip(payloads, results):

            if result["status"] == 201:
                player_id = result["data"]["id"]

                created_ids.append(player_id)

                player = Player.objects.get(
                    pk=player_id
                )

                PlayerCRUDTests.assert_player_fields(
                    self,
                    player,
                    payload,
                )

        self.assertEqual(
            len(created_ids),
            len(set(created_ids)),
        )

        current = self.database_snapshot()

        self.assertEqual(
            len(current["players"]),
            len(original["players"]) + len(created_ids),
        )

        self.assertEqual(
            [
                item for item in current["players"]
                if item["id"] not in created_ids
            ],
            original["players"],
        )

        self.assertEqual(
            current["clubs"],
            original["clubs"],
        )

        self.assertEqual(
            current["leagues"],
            original["leagues"],
        )

        return results

    def test_concurrent_creation_same_club(self):
        self.assert_concurrent_creation(
            [
                self.build_payload(
                    first_name="Erling",
                    last_name="Haaland",
                    shirt_number=9,
                ),
                self.build_payload(
                    first_name="Kevin",
                    last_name="De Bruyne",
                    position="MID",
                    shirt_number=17,
                ),
            ],
            [201, 201],
        )

    def test_concurrent_creation_different_clubs(self):
        self.assert_concurrent_creation(
            [
                self.build_payload(
                    first_name="Player One",
                    club=self.club.pk,
                ),
                self.build_payload(
                    first_name="Player Two",
                    club=self.other_club.pk,
                ),
            ],
            [201, 201],
        )

    def test_concurrent_duplicate_profiles(self):
        payload = self.build_payload(
            first_name="Duplicate",
            last_name="Player",
        )

        results = self.assert_concurrent_creation(
            [payload.copy(), payload.copy()],
            [201, 201],
        )

        self.assertNotEqual(
            results[0]["data"]["id"],
            results[1]["data"]["id"],
        )

        self.assertEqual(
            Player.objects.filter(
                first_name="Duplicate",
                last_name="Player",
                club=self.club,
            ).count(),
            2,
        )

    def test_concurrent_duplicate_shirt_numbers(self):
        self.assert_concurrent_creation(
            [
                self.build_payload(
                    first_name="Player One",
                    shirt_number=25,
                ),
                self.build_payload(
                    first_name="Player Two",
                    shirt_number=25,
                ),
            ],
            [201, 201],
        )

        self.assertEqual(
            Player.objects.filter(
                club=self.club,
                shirt_number=25,
            ).count(),
            2,
        )

    def test_concurrent_valid_and_invalid_position(self):
        results = self.assert_concurrent_creation(
            [
                self.build_payload(
                    first_name="Valid Player"
                ),
                self.build_payload(
                    first_name="Invalid Player",
                    position="XYZ",
                ),
            ],
            [201, 400],
        )

        self.assertIn(
            "position",
            results[1]["data"],
        )

    def test_concurrent_valid_and_future_birth_date(self):
        results = self.assert_concurrent_creation(
            [
                self.build_payload(
                    first_name="Valid Player"
                ),
                self.build_payload(
                    first_name="Invalid Player",
                    date_of_birth=self.future_date().isoformat(),
                ),
            ],
            [201, 400],
        )

        self.assertIn(
            "date_of_birth",
            results[1]["data"],
        )

    def test_concurrent_valid_and_nonexistent_club(self):
        self.assertFalse(
            Club.objects.filter(pk=999999).exists()
        )

        results = self.assert_concurrent_creation(
            [
                self.build_payload(
                    first_name="Valid Player"
                ),
                self.build_payload(
                    first_name="Invalid Player",
                    club=999999,
                ),
            ],
            [201, 400],
        )

        self.assertIn(
            "club",
            results[1]["data"],
        )

    def test_concurrent_valid_and_negative_shirt_number(self):
        results = self.assert_concurrent_creation(
            [
                self.build_payload(
                    first_name="Valid Player"
                ),
                self.build_payload(
                    first_name="Invalid Player",
                    shirt_number=-1,
                ),
            ],
            [201, 400],
        )

        self.assertIn(
            "shirt_number",
            results[1]["data"],
        )


class PlayerConcurrentUpdateTests(TransactionTestCase):

    def setUp(self):
        PlayerClubFilteringTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def database_snapshot(self):
        return PlayerClubCascadeTests.database_snapshot(self)

    def run_concurrent_updates(
        self,
        requests,
        synchronize_updates=True,
    ):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from contextlib import nullcontext
        from unittest.mock import patch
        from django.db import connections, close_old_connections
        from django.urls import reverse
        from rest_framework.test import APIClient
        from players.views import PlayerViewSet

        request_barrier = Barrier(len(requests), timeout=10)
        update_barrier = Barrier(len(requests), timeout=10)

        original_update = PlayerViewSet.update

        def synchronized_update(view, request, *args, **kwargs):
            update_barrier.wait()
            return original_update(
                view, request, *args, **kwargs
            )

        def worker(player_id, payload):
            close_old_connections()

            try:
                client = APIClient()

                url = reverse(
                    "player-detail",
                    args=[player_id],
                )

                request_barrier.wait()

                response = client.patch(
                    url,
                    payload,
                    format="json",
                )

                return {
                    "status": response.status_code,
                    "data": response.data,
                }

            finally:
                connections.close_all()

        context = (
            patch.object(
                PlayerViewSet,
                "update",
                synchronized_update,
            )
            if synchronize_updates
            else nullcontext()
        )

        with context:
            with ThreadPoolExecutor(
                max_workers=len(requests)
            ) as executor:

                futures = [
                    executor.submit(
                        worker,
                        player_id,
                        payload,
                    )
                    for player_id, payload in requests
                ]

                return [
                    future.result(timeout=30)
                    for future in futures
                ]

    def assert_statuses(self, results, expected):
        self.assertEqual(
            [result["status"] for result in results],
            expected,
            results,
        )

    def assert_database_changes(self, original, changes):
        from copy import deepcopy

        expected = deepcopy(original)

        for item in expected["players"]:
            if item["id"] in changes:
                item.update(changes[item["id"]])

        self.assertEqual(
            self.database_snapshot(),
            expected,
        )

    def test_concurrent_updates_different_players(self):
        original = self.database_snapshot()

        results = self.run_concurrent_updates([
            (self.player.pk, {"shirt_number": 10}),
            (self.second_player.pk, {"shirt_number": 18}),
        ])

        self.assert_statuses(results, [200, 200])

        self.assert_database_changes(
            original,
            {
                self.player.pk: {"shirt_number": 10},
                self.second_player.pk: {"shirt_number": 18},
            },
        )

    def test_concurrent_updates_different_fields(self):
        original = self.database_snapshot()

        results = self.run_concurrent_updates([
            (self.player.pk, {"shirt_number": 10}),
            (self.player.pk, {"position": "MID"}),
        ])

        self.assert_statuses(results, [200, 200])

        self.assert_database_changes(
            original,
            {
                self.player.pk: {
                    "shirt_number": 10,
                    "position": "MID",
                },
            },
        )

    def test_concurrent_updates_same_field(self):
        original = self.database_snapshot()

        results = self.run_concurrent_updates([
            (self.player.pk, {"shirt_number": 10}),
            (self.player.pk, {"shirt_number": 20}),
        ])

        self.assert_statuses(results, [200, 200])

        self.player.refresh_from_db()

        self.assertIn(
            self.player.shirt_number,
            [10, 20],
        )

        self.assert_database_changes(
            original,
            {
                self.player.pk: {
                    "shirt_number": self.player.shirt_number,
                },
            },
        )

    def test_concurrent_transfers_different_players(self):
        original = self.database_snapshot()

        results = self.run_concurrent_updates([
            (
                self.player.pk,
                {"club": self.other_club.pk},
            ),
            (
                self.second_player.pk,
                {"club": self.empty_club.pk},
            ),
        ])

        self.assert_statuses(results, [200, 200])

        self.assert_database_changes(
            original,
            {
                self.player.pk: {
                    "club_id": self.other_club.pk,
                },
                self.second_player.pk: {
                    "club_id": self.empty_club.pk,
                },
            },
        )

        self.assertEqual(self.club.players.count(), 0)

    def test_concurrent_transfers_same_player(self):
        original = self.database_snapshot()

        results = self.run_concurrent_updates([
            (
                self.player.pk,
                {"club": self.other_club.pk},
            ),
            (
                self.player.pk,
                {"club": self.empty_club.pk},
            ),
        ])

        self.assert_statuses(results, [200, 200])

        self.player.refresh_from_db()

        self.assertIn(
            self.player.club_id,
            [
                self.other_club.pk,
                self.empty_club.pk,
            ],
        )

        self.assert_database_changes(
            original,
            {
                self.player.pk: {
                    "club_id": self.player.club_id,
                },
            },
        )

        self.assertEqual(
            Club.objects.filter(
                players__pk=self.player.pk
            ).count(),
            1,
        )

    def test_concurrent_transfer_and_position_update(self):
        original = self.database_snapshot()

        results = self.run_concurrent_updates([
            (
                self.player.pk,
                {"club": self.other_club.pk},
            ),
            (
                self.player.pk,
                {"position": "MID"},
            ),
        ])

        self.assert_statuses(results, [200, 200])

        self.assert_database_changes(
            original,
            {
                self.player.pk: {
                    "club_id": self.other_club.pk,
                    "position": "MID",
                },
            },
        )

    def test_concurrent_valid_and_invalid_position(self):
        original = self.database_snapshot()

        results = self.run_concurrent_updates(
            [
                (
                    self.player.pk,
                    {"shirt_number": 10},
                ),
                (
                    self.player.pk,
                    {"position": "XYZ"},
                ),
            ],
            synchronize_updates=False,
        )

        self.assert_statuses(results, [200, 400])

        self.assertIn(
            "position",
            results[1]["data"],
        )

        self.assert_database_changes(
            original,
            {
                self.player.pk: {
                    "shirt_number": 10,
                },
            },
        )

    def test_concurrent_valid_and_invalid_transfer(self):
        original = self.database_snapshot()

        self.assertFalse(
            Club.objects.filter(pk=999999).exists()
        )

        results = self.run_concurrent_updates(
            [
                (
                    self.player.pk,
                    {"club": self.other_club.pk},
                ),
                (
                    self.player.pk,
                    {"club": 999999},
                ),
            ],
            synchronize_updates=False,
        )

        self.assert_statuses(results, [200, 400])

        self.assertIn(
            "club",
            results[1]["data"],
        )

        self.assert_database_changes(
            original,
            {
                self.player.pk: {
                    "club_id": self.other_club.pk,
                },
            },
        )


class PlayerConcurrentDeletionTests(TransactionTestCase):

    def setUp(self):
        PlayerClubFilteringTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def database_snapshot(self):
        return PlayerClubCascadeTests.database_snapshot(self)

    def run_concurrent_requests(self, requests):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import connections, close_old_connections
        from rest_framework.test import APIClient

        barrier = Barrier(len(requests), timeout=10)

        def worker(method, url, payload):
            close_old_connections()

            try:
                client = APIClient()
                client.raise_request_exception = False

                barrier.wait()

                if method == "DELETE":
                    response = client.delete(url)
                elif method == "PATCH":
                    response = client.patch(
                        url, payload, format="json"
                    )
                elif method == "POST":
                    response = client.post(
                        url, payload, format="json"
                    )
                else:
                    raise ValueError(
                        f"Unsupported method: {method}"
                    )

                return {
                    "status": response.status_code,
                    "data": getattr(response, "data", None),
                }

            finally:
                connections.close_all()

        with ThreadPoolExecutor(
            max_workers=len(requests)
        ) as executor:

            futures = [
                executor.submit(worker, *request)
                for request in requests
            ]

            return [
                future.result(timeout=30)
                for future in futures
            ]

    def player_url(self, player_id):
        from django.urls import reverse

        return reverse(
            "player-detail",
            args=[player_id],
        )

    def assert_database_state(
        self,
        original,
        deleted_ids=(),
        changes=None,
    ):
        from copy import deepcopy

        expected = deepcopy(original)
        changes = changes or {}

        expected["players"] = [
            item for item in expected["players"]
            if item["id"] not in deleted_ids
        ]

        for item in expected["players"]:
            if item["id"] in changes:
                item.update(changes[item["id"]])

        self.assertEqual(
            self.database_snapshot(),
            expected,
        )

    def test_concurrent_delete_different_players(self):
        original = self.database_snapshot()

        player_ids = [
            self.player.pk,
            self.second_player.pk,
        ]

        results = self.run_concurrent_requests([
            (
                "DELETE",
                self.player_url(player_ids[0]),
                None,
            ),
            (
                "DELETE",
                self.player_url(player_ids[1]),
                None,
            ),
        ])

        self.assertEqual(
            [result["status"] for result in results],
            [204, 204],
            results,
        )

        self.assert_database_state(
            original,
            deleted_ids=player_ids,
        )

    def test_concurrent_delete_same_player(self):
        original = self.database_snapshot()
        player_id = self.player.pk

        results = self.run_concurrent_requests([
            (
                "DELETE",
                self.player_url(player_id),
                None,
            ),
            (
                "DELETE",
                self.player_url(player_id),
                None,
            ),
        ])

        self.assertCountEqual(
            [result["status"] for result in results],
            [204, 404],
            results,
        )

        self.assert_database_state(
            original,
            deleted_ids=[player_id],
        )

    def test_concurrent_update_and_delete(self):
        original = self.database_snapshot()
        player_id = self.player.pk

        results = self.run_concurrent_requests([
            (
                "PATCH",
                self.player_url(player_id),
                {"shirt_number": 20},
            ),
            (
                "DELETE",
                self.player_url(player_id),
                None,
            ),
        ])

        self.assertIn(
            results[0]["status"],
            [200, 404],
            results,
        )

        self.assertEqual(
            results[1]["status"],
            204,
            results,
        )

        self.assert_database_state(
            original,
            deleted_ids=[player_id],
        )

    def test_concurrent_transfer_and_delete(self):
        original = self.database_snapshot()
        player_id = self.player.pk

        results = self.run_concurrent_requests([
            (
                "PATCH",
                self.player_url(player_id),
                {"club": self.other_club.pk},
            ),
            (
                "DELETE",
                self.player_url(player_id),
                None,
            ),
        ])

        self.assertIn(
            results[0]["status"],
            [200, 404],
            results,
        )

        self.assertEqual(
            results[1]["status"],
            204,
            results,
        )

        self.assert_database_state(
            original,
            deleted_ids=[player_id],
        )

    def test_delete_and_update_unrelated_player(self):
        original = self.database_snapshot()

        deleted_id = self.player.pk
        updated_id = self.other_player.pk

        results = self.run_concurrent_requests([
            (
                "DELETE",
                self.player_url(deleted_id),
                None,
            ),
            (
                "PATCH",
                self.player_url(updated_id),
                {"shirt_number": 25},
            ),
        ])

        self.assertEqual(
            [result["status"] for result in results],
            [204, 200],
            results,
        )

        self.assert_database_state(
            original,
            deleted_ids=[deleted_id],
            changes={
                updated_id: {"shirt_number": 25},
            },
        )

    def test_concurrent_delete_and_create(self):
        original = self.database_snapshot()
        deleted_id = self.player.pk

        payload = self.payload.copy()
        payload.update({
            "first_name": "New",
            "last_name": "Player",
            "shirt_number": 30,
        })

        results = self.run_concurrent_requests([
            (
                "DELETE",
                self.player_url(deleted_id),
                None,
            ),
            (
                "POST",
                self.list_url,
                payload,
            ),
        ])

        self.assertEqual(
            [result["status"] for result in results],
            [204, 201],
            results,
        )

        created_id = results[1]["data"]["id"]

        self.assertNotEqual(created_id, deleted_id)

        player = Player.objects.get(pk=created_id)

        PlayerCRUDTests.assert_player_fields(
            self, player, payload
        )

        current = self.database_snapshot()

        self.assertEqual(
            [
                item for item in current["players"]
                if item["id"] != created_id
            ],
            [
                item for item in original["players"]
                if item["id"] != deleted_id
            ],
        )

        self.assertEqual(
            current["clubs"],
            original["clubs"],
        )

        self.assertEqual(
            current["leagues"],
            original["leagues"],
        )

    def test_transfer_after_destination_club_deletion(self):
        from django.urls import reverse

        destination_id = self.empty_club.pk

        response = self.client.delete(
            reverse(
                "club-detail",
                args=[destination_id],
            )
        )

        self.assertEqual(response.status_code, 204)

        original = self.database_snapshot()

        response = self.client.patch(
            self.player_url(self.player.pk),
            {"club": destination_id},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("club", response.data)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

    def test_update_after_parent_club_deletion(self):
        from django.urls import reverse

        player_id = self.player.pk
        club_id = self.club.pk

        response = self.client.delete(
            reverse(
                "club-detail",
                args=[club_id],
            )
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Player.objects.filter(pk=player_id).exists()
        )

        original = self.database_snapshot()

        response = self.client.patch(
            self.player_url(player_id),
            {"shirt_number": 20},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            self.database_snapshot(),
            original,
        )


class PlayerRelationshipRaceTests(TransactionTestCase):

    def setUp(self):
        PlayerClubFilteringTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def database_snapshot(self):
        return PlayerClubCascadeTests.database_snapshot(self)

    def assert_destination_deletion_race(
        self,
        operation,
    ):
        from copy import deepcopy
        from unittest.mock import patch
        from players.views import PlayerViewSet

        original = self.database_snapshot()

        destination_id = self.empty_club.pk

        expected = deepcopy(original)

        expected["clubs"] = [
            item for item in expected["clubs"]
            if item["id"] != destination_id
        ]

        hook = (
            "perform_create"
            if operation == "POST"
            else "perform_update"
        )

        original_operation = getattr(
            PlayerViewSet,
            hook,
        )

        race_triggered = []

        def delete_destination(view, serializer):
            self.assertEqual(
                serializer.validated_data["club"].pk,
                destination_id,
            )

            Club.objects.filter(
                pk=destination_id
            ).delete()

            self.assertFalse(
                Club.objects.filter(
                    pk=destination_id
                ).exists()
            )

            race_triggered.append(True)

            return original_operation(
                view,
                serializer,
            )

        self.client.raise_request_exception = False

        with patch.object(
            PlayerViewSet,
            hook,
            delete_destination,
        ):
            if operation == "POST":
                payload = self.payload.copy()

                payload.update({
                    "first_name": "Race",
                    "last_name": "Player",
                    "club": destination_id,
                })

                response = self.client.post(
                    self.list_url,
                    payload,
                    format="json",
                )

            else:
                response = self.client.patch(
                    self.detail_url,
                    {"club": destination_id},
                    format="json",
                )

        self.assertEqual(race_triggered, [True])

        current = self.database_snapshot()

        self.assertEqual(
            current["players"],
            original["players"],
        )

        self.assertEqual(
            current["leagues"],
            original["leagues"],
        )

        # The injected deletion may be rolled back
        # if it occurred inside the update transaction.
        self.assertIn(
            current["clubs"],
            [
                original["clubs"],
                expected["clubs"],
            ],
        )

        self.assertEqual(
            response.status_code,
            400,
            getattr(response, "data", None),
        )

        self.assertIn("club", response.data)

    def test_create_after_validated_club_deleted(self):
        self.assert_destination_deletion_race(
            "POST"
        )

    def test_transfer_after_validated_club_deleted(self):
        self.assert_destination_deletion_race(
            "PATCH"
        )


class PlayerIntegrityErrorHandlingTests(TransactionTestCase):

    def setUp(self):
        PlayerClubFilteringTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def database_snapshot(self):
        return PlayerClubCascadeTests.database_snapshot(self)

    def assert_integrity_error_handling(
        self,
        operation,
        known_constraint=True,
    ):
        from unittest.mock import patch
        from django.db import connection, IntegrityError
        from players.serializers import PlayerSerializer

        original = self.database_snapshot()
        original_save = PlayerSerializer.save
        save_triggered = []

        def save_with_integrity_error(serializer, **kwargs):
            player = original_save(serializer, **kwargs)

            save_triggered.append(True)

            self.assertNotEqual(
                self.player_snapshot(),
                original["players"],
            )

            if known_constraint:
                Player.objects.filter(
                    pk=player.pk
                ).update(club_id=999999)

                # Force the actual PostgreSQL foreign
                # key constraint to be checked.
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SET CONSTRAINTS ALL IMMEDIATE"
                    )

            else:
                raise IntegrityError(
                    "Simulated unexpected integrity error"
                )

            return player

        self.client.raise_request_exception = False

        with patch.object(
            PlayerSerializer,
            "save",
            save_with_integrity_error,
        ):
            if operation == "POST":
                payload = self.payload.copy()

                payload.update({
                    "first_name": "Integrity",
                    "last_name": "Test",
                    "club": self.empty_club.pk,
                })

                response = self.client.post(
                    self.list_url,
                    payload,
                    format="json",
                )

            else:
                response = self.client.patch(
                    self.detail_url,
                    {
                        "club": self.other_club.pk,
                        "shirt_number": 25,
                    },
                    format="json",
                )

        self.assertEqual(save_triggered, [True])

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        if known_constraint:
            self.assertEqual(
                response.status_code,
                400,
                getattr(response, "data", None),
            )

            self.assertIn("club", response.data)

        else:
            self.assertEqual(
                response.status_code,
                500,
            )

    def test_create_known_club_integrity_error(self):
        self.assert_integrity_error_handling("POST")

    def test_update_known_club_integrity_error(self):
        self.assert_integrity_error_handling("PATCH")

    def test_create_unexpected_integrity_error(self):
        self.assert_integrity_error_handling(
            "POST",
            known_constraint=False,
        )

    def test_update_unexpected_integrity_error(self):
        self.assert_integrity_error_handling(
            "PATCH",
            known_constraint=False,
        )


class PlayerIntegrityErrorHandlingTests(TransactionTestCase):

    def setUp(self):
        PlayerClubFilteringTests.setUp(self)

    def player_snapshot(self):
        return PlayerCRUDTests.player_snapshot(self)

    def database_snapshot(self):
        return PlayerClubCascadeTests.database_snapshot(self)

    def assert_integrity_error_handling(
        self,
        operation,
        known_constraint=True,
    ):
        from unittest.mock import patch
        from django.db import connection, IntegrityError
        from players.serializers import PlayerSerializer

        original = self.database_snapshot()
        original_save = PlayerSerializer.save
        save_triggered = []

        def save_with_integrity_error(serializer, **kwargs):
            player = original_save(serializer, **kwargs)

            save_triggered.append(True)

            self.assertNotEqual(
                self.player_snapshot(),
                original["players"],
            )

            if known_constraint:
                Player.objects.filter(
                    pk=player.pk
                ).update(club_id=999999)

                # Force the actual PostgreSQL foreign
                # key constraint to be checked.
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SET CONSTRAINTS ALL IMMEDIATE"
                    )

            else:
                raise IntegrityError(
                    "Simulated unexpected integrity error"
                )

            return player

        self.client.raise_request_exception = False

        with patch.object(
            PlayerSerializer,
            "save",
            save_with_integrity_error,
        ):
            if operation == "POST":
                payload = self.payload.copy()

                payload.update({
                    "first_name": "Integrity",
                    "last_name": "Test",
                    "club": self.empty_club.pk,
                })

                response = self.client.post(
                    self.list_url,
                    payload,
                    format="json",
                )

            else:
                response = self.client.patch(
                    self.detail_url,
                    {
                        "club": self.other_club.pk,
                        "shirt_number": 25,
                    },
                    format="json",
                )

        self.assertEqual(save_triggered, [True])

        self.assertEqual(
            self.database_snapshot(),
            original,
        )

        if known_constraint:
            self.assertEqual(
                response.status_code,
                400,
                getattr(response, "data", None),
            )

            self.assertIn("club", response.data)

        else:
            self.assertEqual(
                response.status_code,
                500,
            )

    def test_create_known_club_integrity_error(self):
        self.assert_integrity_error_handling("POST")

    def test_update_known_club_integrity_error(self):
        self.assert_integrity_error_handling("PATCH")

    def test_create_unexpected_integrity_error(self):
        self.assert_integrity_error_handling(
            "POST",
            known_constraint=False,
        )

    def test_update_unexpected_integrity_error(self):
        self.assert_integrity_error_handling(
            "PATCH",
            known_constraint=False,
        )
