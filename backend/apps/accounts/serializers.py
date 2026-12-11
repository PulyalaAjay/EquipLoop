from django.contrib.auth import get_user_model
from rest_framework import serializers

User = get_user_model()


class PublicMemberSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "display_name",
            "neighborhood",
            "city",
            "bio",
            "avatar_url",
            "trust_score",
            "completed_exchanges",
            "verified_neighbor",
        ]

    def get_display_name(self, obj: User) -> str:
        return obj.full_name or obj.email.split("@")[0]


class MemberProfileSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "full_name",
            "display_name",
            "neighborhood",
            "city",
            "bio",
            "avatar_url",
            "credit_balance",
            "trust_score",
            "completed_exchanges",
            "verified_neighbor",
            "date_joined",
        ]
        read_only_fields = [
            "id",
            "email",
            "username",
            "credit_balance",
            "trust_score",
            "completed_exchanges",
            "verified_neighbor",
            "date_joined",
        ]

    def get_display_name(self, obj: User) -> str:
        return obj.full_name or obj.email.split("@")[0]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["email", "full_name", "password", "neighborhood", "city", "bio"]

    def create(self, validated_data):
        email = validated_data["email"].lower().strip()
        base_username = email.split("@")[0][:24] or "member"
        username = base_username
        suffix = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}_{suffix}"
            suffix += 1

        user = User.objects.create_user(
            username=username,
            email=email,
            password=validated_data["password"],
            full_name=validated_data.get("full_name", "").strip(),
            neighborhood=validated_data.get("neighborhood", "Indiranagar").strip() or "Indiranagar",
            city=validated_data.get("city", "Bengaluru").strip() or "Bengaluru",
            bio=validated_data.get("bio", "").strip(),
            credit_balance=10,
        )
        return user
