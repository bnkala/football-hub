from django.shortcuts import render
from rest_framework import viewsets
from config.permissions import IsStaffOrReadOnly

from .models import Match
from .serializers import MatchSerializer
from django.db import transaction, IntegrityError
from competitions.models import KnockoutTie
from rest_framework.exceptions import ValidationError, NotFound
from competitions.knockout import complete_knockout_tie
# Create your views here.


class MatchViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffOrReadOnly]
    queryset = Match.objects.all().order_by("-kickoff")
    serializer_class = MatchSerializer

    def _validate_integer_filter(
        self,
        field,
        value,
        minimum=1,
    ):
        if value is None or value == "":
            return None

        message = (
            "Must be a positive integer."
            if minimum == 1
            else "Must be a non-negative integer."
        )

        try:
            parsed_value = int(value)
        except (TypeError, ValueError) as exc:
            raise ValidationError({
                field: message,
            }) from exc

        if parsed_value < minimum:
            raise ValidationError({
                field: message,
            })

        return parsed_value

    def get_queryset(self):
        from django.db.models import Q

        queryset = super().get_queryset()
        params = self.request.query_params

        league = self._validate_integer_filter(
            "league",
            params.get("league"),
        )

        club = self._validate_integer_filter(
            "club",
            params.get("club"),
        )

        season = self._validate_integer_filter(
            "season",
            params.get("season"),
        )

        competition = self._validate_integer_filter(
            "competition",
            params.get("competition"),
        )

        matchweek = self._validate_integer_filter(
            "matchweek",
            params.get("matchweek"),
            minimum=0,
        )

        match_status = params.get("status")

        if match_status:
            match_status = match_status.upper()

            if match_status not in Match.MatchStatus.values:
                raise ValidationError({
                    "status": (
                        "Must be one of: "
                        + ", ".join(Match.MatchStatus.values)
                        + "."
                    ),
                })

        if league is not None:
            queryset = queryset.filter(
                league_id=league,
            )

        if club is not None:
            queryset = queryset.filter(
                Q(home_club_id=club)
                | Q(away_club_id=club)
            )

        if match_status:
            queryset = queryset.filter(
                status=match_status,
            )

        if matchweek is not None:
            queryset = queryset.filter(
                matchweek=matchweek,
            )

        if season is not None:
            queryset = queryset.filter(
                season_id=season,
            )

        if competition is not None:
            queryset = queryset.filter(
                season__competition_id=competition,
            )

        return queryset


    def _lock_knockout_tie(self, tie_id):
        if not tie_id:
            return None

        try:
            tie = KnockoutTie.objects.select_for_update().get(
                pk=tie_id
            )

        except KnockoutTie.DoesNotExist as exc:
            raise ValidationError({
                "knockout_tie": (
                    "This knockout tie no longer exists. "
                    "Please refresh and retry your request."
                )
            }) from exc

        if tie.is_completed:
            raise ValidationError({
                "knockout_tie": (
                    "This knockout tie is already completed. "
                    "Its fixtures cannot be created, "
                    "modified or deleted."
                )
            })

        return tie


    def _lock_fixture(self, fixture_id):
        try:
            return Match.objects.select_for_update().get(pk=fixture_id)

        except Match.DoesNotExist as exc:
            raise NotFound("This fixture no longer exists") from exc

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                tie = serializer.validated_data.get(
                    "knockout_tie"
                )

                locked_tie = self._lock_knockout_tie(
                    tie.pk if tie else None
                )

                # Revalidate relationships before saving.
                if locked_tie:
                    serializer.validated_data[
                        "knockout_tie"
                    ] = locked_tie

                serializer.validate(
                    serializer.validated_data
                )

                if locked_tie:
                    match = serializer.save(
                        knockout_tie=locked_tie
                    )

                    complete_knockout_tie(locked_tie)
                else:
                    serializer.save()

        except IntegrityError as exc:
            self._handle_integrity_error(exc)

    def perform_update(self, serializer):
        try:
            with transaction.atomic():
                original = serializer.instance

                requested_tie = serializer.validated_data.get(
                    "knockout_tie",
                    original.knockout_tie,
                )

                tie_id = (
                    original.knockout_tie_id
                    or (
                        requested_tie.pk
                        if requested_tie else None
                    )
                )

                locked_tie = self._lock_knockout_tie(tie_id)

                match = self._lock_fixture(original.pk)
                if match.knockout_tie_id != original.knockout_tie_id:
                    raise ValidationError({
                        "knockout_tie": (
                            "The fixture has changed. "
                            "Please retry your request."
                        )
                    })

                serializer.instance = match

                # Revalidate against the locked, current fixture.
                serializer.validate(
                    serializer.validated_data
                )

                if locked_tie:
                    serializer.save(
                        knockout_tie=locked_tie
                    )

                    complete_knockout_tie(locked_tie)
                else:
                    serializer.save()

        except IntegrityError as exc:
            self._handle_integrity_error(exc)

    def perform_destroy(self, instance):
        with transaction.atomic():
            self._lock_knockout_tie(
                instance.knockout_tie_id
            )

            match = self._lock_fixture(instance.pk)

            if match.knockout_tie_id != instance.knockout_tie_id:
                raise ValidationError({
                    "knockout_tie": (
                        "The fixture has changed. "
                        "Please retry your request."
                    )
                })

            match.delete()

    def _handle_integrity_error(self, exc):
        cause = exc.__cause__
        diagnostic = getattr(cause, "diag", None)
        constraint = getattr(
            diagnostic,
            "constraint_name",
            None,
        )

        if constraint == "unique_knockout_tie_leg":
            raise ValidationError({
                "leg": (
                    "A fixture already exists for "
                    "this knockout tie and leg."
                )
            }) from exc

        if constraint == "valid_knockout_fixture_leg":
            raise ValidationError({
                "leg": "Invalid knockout fixture leg."
            }) from exc

        raise exc