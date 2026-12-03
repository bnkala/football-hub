from django.db import IntegrityError, connection, transaction
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError

from clubs.models import Club
from config.permissions import IsStaffOrReadOnly

from .models import Player
from .serializers import PlayerSerializer


class PlayerViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffOrReadOnly]
    queryset = Player.objects.all()
    serializer_class = PlayerSerializer

    def _handle_integrity_error(self, error):
        diagnostic = getattr(
            error.__cause__,
            "diag",
            None,
        )

        constraint = getattr(
            diagnostic,
            "constraint_name",
            None,
        )

        if constraint == (
            "players_player_club_id_3ecbf0aa_fk_clubs_club_id"
        ):
            raise ValidationError({
                "club": "The selected club no longer exists."
            }) from error

        raise error

    def _revalidate_destination_club(self, serializer):
        club = serializer.validated_data.get("club")

        if club is None:
            return

        try:
            current_club = Club.objects.get(pk=club.pk)
        except Club.DoesNotExist:
            raise ValidationError({
                "club": "The selected club no longer exists."
            })

        serializer.validated_data["club"] = current_club

    def create(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                return super().create(
                    request, *args, **kwargs
                )
        except IntegrityError as error:
            self._handle_integrity_error(error)

    def update(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                return super().update(
                    request, *args, **kwargs
                )
        except IntegrityError as error:
            self._handle_integrity_error(error)

    def perform_create(self, serializer):
        self._revalidate_destination_club(serializer)
        return super().perform_create(serializer)

    def perform_update(self, serializer):
        self._revalidate_destination_club(serializer)
        return super().perform_update(serializer)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    def _validate_club_filter(self, value):
        if value is None or value == "":
            return None

        try:
            club_id = int(value)
        except (TypeError, ValueError):
            raise ValidationError({
                "club": "Must be a positive integer."
            })

        if club_id < 1:
            raise ValidationError({
                "club": "Must be a positive integer."
            })

        _, maximum = connection.ops.integer_field_range(
            Club._meta.pk.get_internal_type()
        )

        if maximum is not None and club_id > maximum:
            raise ValidationError({
                "club": "Club ID exceeds the supported range."
            })

        return club_id

    def _validate_position_filter(self, value):
        if value is None or value == "":
            return None

        position = value.upper()

        if position not in Player.Position.values:
            allowed_positions = ", ".join(
                Player.Position.values
            )

            raise ValidationError({
                "position": (
                    f"Invalid position. "
                    f"Allowed values: {allowed_positions}."
                )
            })

        return position

    def get_queryset(self):
        queryset = super().get_queryset()

        club = self._validate_club_filter(
            self.request.query_params.get("club")
        )

        position = self._validate_position_filter(
            self.request.query_params.get("position")
        )

        if club is not None:
            queryset = queryset.filter(club_id=club)

        if position is not None:
            queryset = queryset.filter(position=position)

        if self.action in (
            "update",
            "partial_update",
            "destroy",
        ):
            queryset = queryset.select_for_update()

        return queryset
