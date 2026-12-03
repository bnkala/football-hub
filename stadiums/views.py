from django.db import connection, IntegrityError, transaction
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError

from clubs.models import Club
from leagues.models import League

from config.permissions import IsStaffOrReadOnly

from .models import Stadium
from .serializers import StadiumSerializer


class StadiumViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffOrReadOnly]
    queryset = Stadium.objects.all()
    serializer_class = StadiumSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        club = self.request.query_params.get("club")

        if club not in (None, ""):
            try:
                club_id = int(club)
            except (TypeError, ValueError):
                raise ValidationError({
                    "club": "Club must be a positive integer."
                })

            if club_id < 1:
                raise ValidationError({
                    "club": "Club must be a positive integer."
                })

            club_pk = (
                Stadium._meta
                .get_field("club")
                .target_field
            )

            _, max_value = (
                connection.ops.integer_field_range(
                    club_pk.get_internal_type()
                )
            )

            if max_value is not None and club_id > max_value:
                raise ValidationError({
                    "club": "Club ID exceeds the supported range."
                })

            queryset = queryset.filter(
                club_id=club_id
            )

        city = self.request.query_params.get("city")

        if city not in (None, ""):
            city = city.strip()

            if not city:
                raise ValidationError({
                    "city": "City must not be blank."
                })

            max_length = (
                Stadium._meta
                .get_field("city")
                .max_length
            )

            if len(city) > max_length:
                raise ValidationError({
                    "city": (
                        f"City must not exceed "
                        f"{max_length} characters."
                    )
                })

            queryset = queryset.filter(
                city__iexact=city
            )

        league = self.request.query_params.get("league")

        if league not in (None, ""):
            try:
                league_id = int(league)
            except (TypeError, ValueError):
                raise ValidationError({
                    "league": "League must be a positive integer."
                })

            if league_id < 1:
                raise ValidationError({
                    "league": "League must be a positive integer."
                })

            _, max_value = (
                connection.ops.integer_field_range(
                    League._meta.pk.get_internal_type()
                )
            )

            if max_value is not None and league_id > max_value:
                raise ValidationError({
                    "league": "League ID exceeds the supported range."
                })

            queryset = queryset.filter(
                club__league_id=league_id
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

        if constraint_name == "stadiums_stadium_club_id_key":
            raise ValidationError(
                {
                    "club": (
                        "This club already has "
                        "an assigned stadium."
                    )
                }
            ) from exc

        if constraint_name == "stadiums_stadium_club_id_06d7f87b_fk_clubs_club_id":
            raise ValidationError(
                {
                    "club": (
                        "The selected club "
                        "no longer exists."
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
            raise ValidationError({
                "club": "The selected club no longer exists."
            })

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
