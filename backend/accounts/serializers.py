from rest_framework import serializers

from .models import User


class MeSerializer(serializers.ModelSerializer):
    """`Me` object in API_SPEC.md. Only display_name and theme can be changed."""

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "display_name",
            "avatar_url",
            "active_role",
            "is_admin",
            "theme",
            "age_confirmed",
            "date_joined",
        ]
        read_only_fields = [f for f in fields if f not in ("display_name", "theme")]
