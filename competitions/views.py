from django.shortcuts import render
from rest_framework import viewsets
from config.permissions import IsStaffOrReadOnly

from .models import Competition, Season, CompetitionEntry, CompetitionGroup
from .serializers import CompetitionSerializer, SeasonSerializer, CompetitionEntrySerializer, KnockoutProgressionSerializer, CompetitionGroupSerializer
from rest_framework.decorators import action
from rest_framework.response import Response
from .standings import calculate_standings, calculate_group_standings
from rest_framework.permissions import IsAdminUser
from rest_framework import status
from competitions.models import KnockoutRound
from competitions.knockout import progress_knockout_round
from rest_framework.exceptions import ValidationError
from django.db.models.deletion import ProtectedError
from django.db import IntegrityError, transaction
from django.db.models import Q
from rest_framework.exceptions import ValidationError
from fixtures.models import Match
from .models import KnockoutTie
# Create your views here.


class CompetitionViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffOrReadOnly]
    queryset = Competition.objects.all()
    serializer_class = CompetitionSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        competition_type = self.request.query_params.get("type")
        country = self.request.query_params.get("country")
        confederation = self.request.query_params.get("confederation")

        if competition_type:
            queryset = queryset.filter(competition_type=competition_type.upper())

        if country:
            queryset = queryset.filter(country__iexact=country)

        if confederation:
            queryset = queryset.filter(confederation__iexact=confederation)

        return queryset

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as exc:
            raise ValidationError({
                "competition": (
                    "This competition cannot be deleted "
                    "because it contains seasons with "
                    "fixtures or occupied groups."
                ),
            }) from exc


class SeasonViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffOrReadOnly]
    queryset = Season.objects.all().order_by("-start_date")
    serializer_class = SeasonSerializer

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()

        except IntegrityError as exc:
            self._handle_integrity_error(exc)

    def perform_update(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()

        except IntegrityError as exc:
            self._handle_integrity_error(exc)

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as exc:
            raise ValidationError({
                "season": (
                    "This season cannot be deleted "
                    "while it contains fixtures "
                    "or occupied groups."
                ),
            }) from exc

    def _handle_integrity_error(self, exc):
        cause = exc.__cause__
        diagnostic = getattr(cause, "diag", None)

        constraint = getattr(
            diagnostic,
            "constraint_name",
            None,
        )

        if constraint == "unique_current_season_per_competition":
            raise ValidationError({
                "is_current": (
                    "This competition already has a current "
                    "season. Deactivate the existing current "
                    "season before activating another."
                ),
            }) from exc

        if constraint == "unique_competition_season":
            raise ValidationError({
                "non_field_errors": [
                    "A season with this name already exists "
                    "for this competition."
                ],
            }) from exc

        if constraint == "valid_season_date_range":
            raise ValidationError({
                "end_date": "The end date cannot be earlier than the start date."
            }) from exc

        raise exc

    def get_queryset(self):
        queryset = super().get_queryset()

        competition = self.request.query_params.get("competition")
        current = self.request.query_params.get("current")

        if competition:
            try:
                competition_id = int(competition)
            except (TypeError, ValueError):
                raise ValidationError({
                    "competition": (
                        "Competition must be a positive integer."
                    ),
                })

            if competition_id <= 0:
                raise ValidationError({
                    "competition": (
                        "Competition must be a positive integer."
                    ),
                })

            queryset = queryset.filter(
                competition_id=competition_id,
            )

        if current:
            current_value = current.lower()

            if current_value in ("true", "1"):
                queryset = queryset.filter(is_current=True)

            elif current_value in ("false", "0"):
                queryset = queryset.filter(is_current=False)

            else:
                raise ValidationError({
                    "current": (
                        "Current must be true, false, 1 or 0."
                    ),
                })

        return queryset

    @action(detail=True, methods=["get"], url_path="standings")
    def standings(self, request, pk=None):
        season = self.get_object()

        table = calculate_standings(season)

        return Response({
            "competition": season.competition.name,
            "season": season.name,
            "standings": table,
        })

    @action(
        detail=True,
        methods=["get"],
        url_path="group-standings",
    )
    def group_standings(self, request, pk=None):
        season = self.get_object()

        groups = calculate_group_standings(season)

        return Response({
            "competition": season.competition.name,
            "season": season.name,
            "groups": groups,
        })


class CompetitionEntryViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffOrReadOnly]
    queryset = CompetitionEntry.objects.all()
    serializer_class = CompetitionEntrySerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        filters = {
            "season": "season_id",
            "club": "club_id",
            "competition": "season__competition_id",
        }

        for parameter, lookup in filters.items():
            value = self.request.query_params.get(parameter)

            if not value:
                continue

            try:
                filter_id = int(value)
            except (TypeError, ValueError):
                raise ValidationError({
                    parameter: (
                        f"{parameter.capitalize()} "
                        "must be a positive integer."
                    ),
                })

            if filter_id <= 0:
                raise ValidationError({
                    parameter: (
                        f"{parameter.capitalize()} "
                        "must be a positive integer."
                    ),
                })

            queryset = queryset.filter(
                **{lookup: filter_id}
            )

        return queryset

    def perform_destroy(self, instance):
        participant_filter = (
            Q(home_club_id=instance.club_id)
            | Q(away_club_id=instance.club_id)
        )

        fixtures_exist = Match.objects.filter(
            participant_filter,
            season_id=instance.season_id,
        ).exists()

        knockout_ties_exist = KnockoutTie.objects.filter(
            participant_filter,
            knockout_round__season_id=instance.season_id,
        ).exists()

        if fixtures_exist or knockout_ties_exist:
            raise ValidationError({
                "entry": (
                    "This competition entry cannot be deleted "
                    "after fixtures or knockout ties "
                    "have been created."
                ),
            })

        instance.delete()

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()

        except IntegrityError as exc:
            self._handle_integrity_error(exc)

    def perform_update(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()

        except IntegrityError as exc:
            self._handle_integrity_error(exc)

    def _handle_integrity_error(self, exc):
        cause = exc.__cause__
        diagnostic = getattr(cause, "diag", None)

        constraint = getattr(
            diagnostic,
            "constraint_name",
            None,
        )

        if constraint == "unique_club_per_competition_season":
            raise ValidationError({
                "non_field_errors": [
                    "This club is already registered "
                    "for this season."
                ],
            }) from exc

        raise exc


class KnockoutRoundViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = KnockoutRound.objects.all()
    permission_classes = [IsStaffOrReadOnly]

    def get_serializer_class(self):
        from rest_framework import serializers

        class KnockoutRoundSerializer(serializers.ModelSerializer):
            class Meta:
                model = KnockoutRound
                fields = "__all__"

        return KnockoutRoundSerializer

    @action(
        detail=True,
        methods=["post"],
        url_path="progress",
        permission_classes=[IsAdminUser],
    )
    def progress(self, request, pk=None):
        knockout_round = self.get_object()

        serializer = KnockoutProgressionSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:
            new_ties = progress_knockout_round(
                knockout_round,
                first_kickoff=serializer.validated_data.get(
                    "first_kickoff"
                ),
                days_between_legs=serializer.validated_data.get(
                    "days_between_legs", 7
                ),
            )

        except ValueError as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "message": "Knockout round progressed successfully.",
                "created_ties": [
                    {
                        "id": tie.id,
                        "home_club": tie.home_club_id,
                        "away_club": tie.away_club_id,
                        "is_completed": tie.is_completed,
                    }
                    for tie in new_ties
                ],
            },
            status=status.HTTP_201_CREATED,
        )

class CompetitionGroupViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffOrReadOnly]
    queryset = CompetitionGroup.objects.all().order_by(
        "season_id", "name"
    )
    serializer_class = CompetitionGroupSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        season = self.request.query_params.get("season")
        competition = self.request.query_params.get("competition")

        if season:
            queryset = queryset.filter(season_id=season)

        if competition:
            queryset = queryset.filter(
                season__competition_id=competition
            )

        return queryset

    def perform_destroy(self, instance):
        if instance.entries.exists():
            raise ValidationError({
                "group": (
                    "A group cannot be deleted while "
                    "clubs are assigned to it."
                )
            })

        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError({
                "group": (
                    "A group cannot be deleted while "
                    "it has protected relationships."
                )
            })
