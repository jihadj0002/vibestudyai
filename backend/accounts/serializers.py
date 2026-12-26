from django.contrib.auth import authenticate
from rest_framework import serializers

from .models import AcademicAffiliation, StudentProfile, User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "username", "role", "date_joined", "is_active")
        read_only_fields = ("id", "role", "date_joined", "is_active")


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ("email", "username", "password", "password_confirm")

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value.lower()

    def validate(self, data):
        if data["password"] != data["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        return data

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        user = User.objects.create_user(
            email=validated_data["email"],
            username=validated_data.get("username", validated_data["email"].split("@")[0]),
            password=validated_data["password"],
        )
        StudentProfile.objects.create(user=user)
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()

    def validate(self, data):
        user = authenticate(email=data["email"], password=data["password"])
        if not user:
            raise serializers.ValidationError("Invalid email or password.")
        if not user.is_active:
            raise serializers.ValidationError("Account is disabled.")
        data["user"] = user
        return data


class TokenResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = UserSerializer()


class StudentProfileSerializer(serializers.ModelSerializer):
    completeness = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        exclude = ("id", "user", "created_at", "updated_at")
        extra_kwargs = {  # noqa: RUF012
            field: {"required": False}
            for field in (
                "bio",
                "country",
                "university",
                "department",
                "academic_program",
                "semester",
                "academic_year",
                "preferred_explanation_style",
                "learning_objectives",
            )
        }

    def get_completeness(self, obj) -> dict:
        return obj.completeness()


class AcademicAffiliationSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicAffiliation
        fields = "__all__"
        read_only_fields = ("id", "user", "created_at", "updated_at")


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        try:
            User.objects.get(email__iexact=value)
        except User.DoesNotExist:
            pass
        return value.lower()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(min_length=8)
    new_password_confirm = serializers.CharField(min_length=8)

    def validate(self, data):
        if data["new_password"] != data["new_password_confirm"]:
            raise serializers.ValidationError({"new_password_confirm": "Passwords do not match."})
        return data


class EmailVerificationSerializer(serializers.Serializer):
    key = serializers.CharField()


class DetailSerializer(serializers.Serializer):
    detail = serializers.CharField()


class AccessTokenSerializer(serializers.Serializer):
    access = serializers.CharField()


class MeSerializer(UserSerializer):
    profile = StudentProfileSerializer(allow_null=True)

    class Meta(UserSerializer.Meta):
        fields = (*UserSerializer.Meta.fields, "profile")


class GoogleLoginSerializer(serializers.Serializer):
    id_token = serializers.CharField()


class EmailVerifyConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
