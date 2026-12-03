from django.db.models import Q
from rest_framework import serializers

from fixtures.models import Match
from .models import Competition, Season, CompetitionEntry, CompetitionGroup, KnockoutTie


class CompetitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Competition
        fields = "__all__"


class SeasonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Season
        fields = "__all__"

    def get_validators(self):
        from rest_framework.validators import UniqueTogetherValidator

        # Preserve custom field-specific current-season validation.
        # The database constraint remains the final integrity safeguard.
        return [
            validator
            for validator in super().get_validators()
            if not (
                isinstance(validator, UniqueTogetherValidator)
                and tuple(validator.fields) == ("competition",)
                and getattr(validator, "condition", None)
                == Q(is_current=True)
            )
        ]

    def validate(self, attrs):
        instance = self.instance

        start_date = attrs.get(
            "start_date",
            getattr(instance, "start_date", None),
        )

        end_date = attrs.get(
            "end_date",
            getattr(instance, "end_date", None),
        )

        competition = attrs.get(
            "competition",
            getattr(instance, "competition", None),
        )

        is_current = attrs.get(
            "is_current",
            getattr(instance, "is_current", False),
        )

        # Validate season date range.
        if (
            start_date is not None
            and end_date is not None
            and end_date < start_date
        ):
            raise serializers.ValidationError({
                "end_date": (
                    "The end date cannot be earlier "
                    "than the start date."
                ),
            })

        # Allow only one current season per competition.
        if is_current and competition is not None:
            current_seasons = Season.objects.filter(
                competition=competition,
                is_current=True,
            )

            if instance is not None:
                current_seasons = current_seasons.exclude(
                    pk=instance.pk,
                )

            if current_seasons.exists():
                raise serializers.ValidationError({
                    "is_current": (
                        "This competition already has a current "
                        "season. Deactivate the existing current "
                        "season before activating another."
                    ),
                })

        return attrs

class CompetitionEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = CompetitionEntry
        fields = "__all__"

    def validate(self, attrs):
        instance = self.instance

        season = attrs.get(
            "season",
            getattr(instance, "season", None),
        )

        club = attrs.get(
            "club",
            getattr(instance, "club", None),
        )

        group = attrs.get(
            "group",
            getattr(instance, "group", None),
        )

        # Ensure the group belongs to the selected season.
        if group is not None and group.season_id != getattr(
            season, "id", None
        ):
            raise serializers.ValidationError({
                "group": (
                    "The selected group must belong "
                    "to the selected season."
                )
            })

        if instance is not None:

            club_changed = (
                instance.club_id != getattr(club, "id", None)
            )

            season_changed = (
                instance.season_id != getattr(season, "id", None)
            )

            participant_filter = (
                Q(home_club_id=instance.club_id)
                | Q(away_club_id=instance.club_id)
            )

            # Protect club and season reassignment.
            if club_changed or season_changed:

                fixtures_exist = Match.objects.filter(
                    participant_filter,
                    season_id=instance.season_id,
                ).exists()

                knockout_ties_exist = KnockoutTie.objects.filter(
                    participant_filter,
                    knockout_round__season_id=instance.season_id,
                ).exists()

                if fixtures_exist or knockout_ties_exist:
                    errors = {}

                    if club_changed:
                        errors["club"] = (
                            "The club cannot be changed "
                            "after fixtures or knockout ties "
                            "have been created."
                        )

                    if season_changed:
                        errors["season"] = (
                            "The season cannot be changed "
                            "after fixtures or knockout ties "
                            "have been created."
                        )

                    raise serializers.ValidationError(errors)

            # Protect group reassignment after
            # non-knockout fixtures exist.
            new_group_id = group.id if group else None

            if instance.group_id != new_group_id:

                fixtures_exist = Match.objects.filter(
                    participant_filter,
                    season_id=instance.season_id,
                    knockout_tie__isnull=True,
                ).exists()

                if fixtures_exist:
                    raise serializers.ValidationError({
                        "group": (
                            "The group cannot be changed "
                            "after non-knockout fixtures "
                            "have been created."
                        )
                    })

        return attrs

class KnockoutProgressionSerializer(serializers.Serializer):
    first_kickoff = serializers.DateTimeField(
        required=False,
    )

    days_between_legs = serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=365,
        default=7,
    )

    def validate(self, attrs):
        if (
            "days_between_legs" in self.initial_data
            and "first_kickoff" not in attrs
        ):
            raise serializers.ValidationError({
                "first_kickoff": (
                    "A kickoff date is required when "
                    "specifying days between legs."
                )
            })

        return attrs

class CompetitionGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = CompetitionGroup
        fields = "__all__"

    def validate(self, attrs):
        instance = self.instance

        season = attrs.get(
            "season",
            getattr(instance, "season", None),
        )

        if instance is not None:
            if season.id != instance.season_id:
                raise serializers.ValidationError({
                    "season": (
                        "The season of an existing group "
                        "cannot be changed."
                    )
                })

        # Prevent introducing groups into a season
        # that already contains non-knockout fixtures.
        if instance is None:
            if not season.groups.exists():
                if Match.objects.filter(
                    season=season,
                    knockout_tie__isnull=True,
                ).exists():
                    raise serializers.ValidationError({
                        "season": (
                            "Groups cannot be introduced "
                            "after non-knockout fixtures "
                            "have been created."
                        )
                    })

        return attrs
