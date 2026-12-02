from django.utils import timezone
from rest_framework import serializers

from .models import Manager


class ManagerSerializer(serializers.ModelSerializer):

    class Meta:
        model = Manager
        fields = "__all__"

    def validate_date_of_birth(self, value):
        if value is not None:
            if value > timezone.localdate():
                raise serializers.ValidationError(
                    "Date of birth cannot be in the future."
                )

        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)

        instance = self.instance

        date_of_birth = attrs.get(
            "date_of_birth",
            getattr(instance, "date_of_birth", None),
        )

        appointed_date = attrs.get(
            "appointed_date",
            getattr(instance, "appointed_date", None),
        )

        if (
            date_of_birth is not None
            and appointed_date is not None
            and appointed_date < date_of_birth
        ):
            raise serializers.ValidationError({
                "appointed_date": (
                    "Appointment date cannot be "
                    "before date of birth."
                )
            })

        return attrs
