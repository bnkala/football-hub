from django.db import connection, IntegrityError, transaction
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError

from clubs.models import Club
from leagues.models import League
from config.permissions import IsStaffOrReadOnly

from .models import Manager
from .serializers import ManagerSerializer


class ManagerViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffOrReadOnly]
    queryset = Manager.objects.all()
    serializer_class = ManagerSerializer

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

    def _validate_nationality_filter(self, value):
        if value is None or value == "":
            return None

        nationality = value.strip()

        if not nationality:
            raise ValidationError({
                "nationality": (
                    "Must not contain only whitespace."
                )
            })

        maximum = Manager._meta.get_field(
            "nationality"
        ).max_length

        if len(nationality) > maximum:
            raise ValidationError({
                "nationality": (
                    f"Must not exceed {maximum} characters."
                )
            })

        return nationality

    def _validate_league_filter(self, value):
        if value is None or value == "":
            return None

        try:
            league_id = int(value)
        except (TypeError, ValueError):
            raise ValidationError({
                "league": "Must be a positive integer."
            })

        if league_id < 1:
            raise ValidationError({
                "league": "Must be a positive integer."
            })

        _, maximum = connection.ops.integer_field_range(
            League._meta.pk.get_internal_type()
        )

        if maximum is not None and league_id > maximum:
            raise ValidationError({
                "league": (
                    "League ID exceeds the supported range."
                )
            })

        return league_id

    def get_queryset(self):
        queryset = super().get_queryset()

        club = self._validate_club_filter(
            self.request.query_params.get("club")
        )

        nationality = self._validate_nationality_filter(
            self.request.query_params.get("nationality")
        )

        league = self._validate_league_filter(
            self.request.query_params.get("league")
        )

        if club is not None:
            queryset = queryset.filter(club_id=club)

        if nationality is not None:
            queryset = queryset.filter(
                nationality__iexact=nationality
            )

        if league is not None:
            queryset = queryset.filter(
                club__league_id=league
            )

        if self.action in (
            "update",
            "partial_update",
            "destroy",
        ):
            queryset = queryset.select_for_update(
                of=("self",)
            )

        return queryset


    def _handle_integrity_error(self, exc):
        diagnostic = getattr(
            exc.__cause__,
            "diag",
            None,
        )

        constraint_name = getattr(
            diagnostic,
            "constraint_name",
            None,
        )

        if constraint_name == "managers_manager_club_id_key":
            raise ValidationError(
                {
                    "club": (
                        "This club already has "
                        "an assigned manager."
                    )
                }
            ) from exc

        if constraint_name == (
            "managers_manager_club_id_81b031d9_fk_clubs_club_id"
        ):
            raise ValidationError(
                {
                    "club": (
                        "The selected club no longer exists."
                    )
                }
            ) from exc

        raise exc


    def _revalidate_destination_club(self, serializer):
        club = serializer.validated_data.get("club")

        if club is None:
            return

        current_club = Club.objects.filter(
            pk=club.pk
        ).first()

        if current_club is None:
            raise ValidationError(
                {
                    "club": (
                        "The selected club no longer exists."
                    )
                }
            )

        serializer.validated_data["club"] = current_club


    def perform_create(self, serializer):
        self._revalidate_destination_club(serializer)

        super().perform_create(serializer)

    def perform_update(self, serializer):
        self._revalidate_destination_club(serializer)

        super().perform_update(serializer)


    def create(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                return super().create(
                    request,
                    *args,
                    **kwargs,
                )

        except IntegrityError as exc:
            self._handle_integrity_error(exc)

    def update(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                return super().update(
                    request,
                    *args,
                    **kwargs,
                )

        except IntegrityError as exc:
            self._handle_integrity_error(exc)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        return super().destroy(
            request,
            *args,
            **kwargs,
        )
