from rest_framework import serializers

from .models import Role, User


class MeSerializer(serializers.ModelSerializer):
    """`Me` object in API_SPEC.md. Only display_name and theme can be changed."""

    # req_031: the name others see; plain text, 1–50 characters after trimming (DRF trims by default).
    display_name = serializers.CharField(min_length=1, max_length=50)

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


class UserPublicSerializer(serializers.ModelSerializer):
    """`UserPublic` object in API_SPEC.md."""

    class Meta:
        model = User
        fields = ["id", "display_name", "avatar_url"]


class RoleSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=Role.choices)
