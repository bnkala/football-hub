from django.utils import timezone
from rest_framework import serializers

from .models import Stadium


class StadiumSerializer(serializers.ModelSerializer):

    class Meta:
        model = Stadium
        fields = "__all__"

    def validate_capacity(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "Stadium capacity must be at least 1."
            )

        return value

    def validate_opened(self, value):
        if value is None:
            return value

        if value < 1:
            raise serializers.ValidationError(
                "Opening year must be at least 1."
            )

        if value > timezone.now().year:
            raise serializers.ValidationError(
                "Opening year cannot be in the future."
            )

        return value
