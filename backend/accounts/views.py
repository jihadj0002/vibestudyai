import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status, throttling
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from . import lockout
from .models import StudentProfile
from .serializers import (
    AcademicAffiliationSerializer,
    AccessTokenSerializer,
    DetailSerializer,
    EmailVerifyConfirmSerializer,
    GoogleLoginSerializer,
    LoginSerializer,
    MeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    StudentProfileSerializer,
    TokenResponseSerializer,
    UserSerializer,
)

User = get_user_model()
logger = logging.getLogger(__name__)


class RegisterAnonThrottle(throttling.AnonRateThrottle):
    scope = "register"


class PasswordResetAnonThrottle(throttling.AnonRateThrottle):
    scope = "password_reset"


class GoogleLoginAnonThrottle(throttling.AnonRateThrottle):
    scope = "google_login"


class RefreshAnonThrottle(throttling.AnonRateThrottle):
    scope = "refresh"


ACCESS_MAX_AGE = 60 * 15
REFRESH_MAX_AGE = 60 * 60 * 24 * 7


def _set_jwt_cookies(response, access: str, refresh: str):
    response.set_cookie(
        "access_token",
        access,
        max_age=ACCESS_MAX_AGE,
        httponly=True,
        samesite="Lax",
        path="/",
        secure=not settings.DEBUG,
    )
    response.set_cookie(
        "refresh_token",
        refresh,
        max_age=REFRESH_MAX_AGE,
        httponly=True,
        samesite="Strict",
        path="/api/v1/auth/refresh/",
        secure=not settings.DEBUG,
    )


def _clear_jwt_cookies(response):
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/api/v1/auth/refresh/")


def _build_token_response(user):
    refresh = RefreshToken.for_user(user)
    data = {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "user": UserSerializer(user).data,
    }
    data = TokenResponseSerializer(data).data
    return data


# --- Register ---


@extend_schema(
    request=RegisterSerializer,
    responses={
        201: TokenResponseSerializer,
        400: OpenApiResponse(description="Validation error."),
    },
    auth=[],
)
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([RegisterAnonThrottle])
def register_view(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    logger.info("user registered: %s", user.email)
    tokendata = _build_token_response(user)
    response = Response(tokendata, status=status.HTTP_201_CREATED)
    _set_jwt_cookies(response, tokendata["access"], tokendata["refresh"])
    return response


# --- Login ---


@extend_schema(
    request=LoginSerializer,
    responses={
        200: TokenResponseSerializer,
        400: OpenApiResponse(description="Invalid credentials."),
        429: OpenApiResponse(description="Too many failed attempts."),
    },
    auth=[],
)
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([throttling.AnonRateThrottle])
def login_view(request):
    email = str(request.data.get("email") or "")
    if email and lockout.is_locked(email):
        response = Response(
            {"detail": "Too many failed attempts. Try again later."},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )
        response["Retry-After"] = str(lockout.lockout_remaining(email) or 60)
        return response
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        if email:
            lockout.record_failure(email)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    user = serializer.validated_data["user"]
    lockout.reset_failures(user.email)
    logger.info("user logged in: %s", user.email)
    tokendata = _build_token_response(user)
    response = Response(tokendata)
    _set_jwt_cookies(response, tokendata["access"], tokendata["refresh"])
    return response


# --- Logout ---


@extend_schema(request=None, responses=DetailSerializer)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    refresh_token = request.COOKIES.get("refresh_token") or request.data.get("refresh")
    if refresh_token:
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except (TokenError, InvalidToken, AttributeError):
            pass
    response = Response({"detail": "Logged out."})
    _clear_jwt_cookies(response)
    return response


# --- Token Refresh (cookie-based) ---


class RefreshRateThrottle(throttling.AnonRateThrottle):
    rate = "5/min"


@extend_schema(
    request=None,
    responses={
        200: AccessTokenSerializer,
        401: OpenApiResponse(description="Refresh token missing, invalid or expired."),
    },
    auth=[],
)
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([RefreshAnonThrottle])
def refresh_view(request):
    raw_token = request.COOKIES.get("refresh_token") or request.data.get("refresh")
    if not raw_token:
        return Response(
            {"detail": "Refresh token not provided."}, status=status.HTTP_401_UNAUTHORIZED
        )
    try:
        refresh = RefreshToken(raw_token)
        access = str(refresh.access_token)
        response = Response({"access": access})
        response.set_cookie(
            "access_token",
            access,
            max_age=ACCESS_MAX_AGE,
            httponly=True,
            samesite="Lax",
            path="/",
            secure=not settings.DEBUG,
        )
        return response
    except TokenError:
        return Response(
            {"detail": "Refresh token is invalid or expired."}, status=status.HTTP_401_UNAUTHORIZED
        )


# --- Me ---


@extend_schema(responses=MeSerializer)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me_view(request):
    data = UserSerializer(request.user).data
    try:
        profile = request.user.profile
        data["profile"] = StudentProfileSerializer(profile).data
    except StudentProfile.DoesNotExist:
        data["profile"] = None
    return Response(data)


# --- Profile ---


@extend_schema(methods=["GET"], responses=StudentProfileSerializer)
@extend_schema(
    methods=["PATCH"],
    request=StudentProfileSerializer,
    responses=StudentProfileSerializer,
)
@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def profile_view(request):
    profile, _ = StudentProfile.objects.get_or_create(user=request.user)
    if request.method == "GET":
        return Response(StudentProfileSerializer(profile).data)
    serializer = StudentProfileSerializer(profile, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    logger.info("profile updated: %s", request.user.email)
    return Response(serializer.data)


# --- Academic Affiliations ---


@extend_schema(methods=["GET"], responses=AcademicAffiliationSerializer(many=True))
@extend_schema(
    methods=["POST"],
    request=AcademicAffiliationSerializer,
    responses={201: AcademicAffiliationSerializer},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def affiliations_view(request):
    if request.method == "POST":
        serializer = AcademicAffiliationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    qs = request.user.affiliations.all()
    return Response(AcademicAffiliationSerializer(qs, many=True).data)


@extend_schema(methods=["GET"], responses=AcademicAffiliationSerializer)
@extend_schema(
    methods=["PATCH"],
    request=AcademicAffiliationSerializer,
    responses=AcademicAffiliationSerializer,
)
@extend_schema(
    methods=["DELETE"],
    responses={204: OpenApiResponse(description="Affiliation deleted.")},
)
@api_view(["GET", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def affiliation_detail_view(request, pk: int):
    try:
        affiliation = request.user.affiliations.get(pk=pk)
    except Exception:
        return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
    if request.method == "GET":
        return Response(AcademicAffiliationSerializer(affiliation).data)
    if request.method == "DELETE":
        affiliation.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    serializer = AcademicAffiliationSerializer(affiliation, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


# --- Google Sign-in ---


class GoogleLoginRateThrottle(throttling.AnonRateThrottle):
    rate = "10/min"


@extend_schema(
    request=GoogleLoginSerializer,
    responses={
        200: TokenResponseSerializer,
        400: OpenApiResponse(description="Missing or invalid Google ID token."),
        501: OpenApiResponse(description="Google sign-in is not configured."),
    },
    auth=[],
)
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([GoogleLoginAnonThrottle])
def google_login_view(request):
    id_token = request.data.get("id_token")
    if not id_token:
        return Response({"detail": "id_token is required."}, status=status.HTTP_400_BAD_REQUEST)

    client_id = getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", None)
    if not client_id:
        return Response(
            {"detail": "Google sign-in is not configured."}, status=status.HTTP_501_NOT_IMPLEMENTED
        )

    try:
        from google.auth.transport import requests as google_requests
        from google.oauth2 import id_token as google_id_token

        info = google_id_token.verify_oauth2_token(id_token, google_requests.Request(), client_id)
        if info.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
            raise ValueError("Wrong issuer.")
    except ValueError as exc:
        return Response(
            {"detail": f"Token verification failed: {exc}"}, status=status.HTTP_400_BAD_REQUEST
        )

    email = info.get("email")
    if not email:
        return Response(
            {"detail": "Google account has no email."}, status=status.HTTP_400_BAD_REQUEST
        )

    user, created = User.objects.get_or_create(
        email__iexact=email,
        defaults={
            "email": email.lower(),
            "username": email.split("@")[0],
            "role": "student",
        },
    )
    if created:
        StudentProfile.objects.create(
            user=user,
            bio=f"I study at {info.get('hd', '')}" if info.get("hd") else "",
        )
    user.backend = "django.contrib.auth.backends.ModelBackend"
    logger.info("google sign-in: %s (created=%s)", email, created)

    tokendata = _build_token_response(user)
    response = Response(tokendata)
    _set_jwt_cookies(response, tokendata["access"], tokendata["refresh"])
    return response


# --- Password Reset ---


class PasswordResetRateThrottle(throttling.AnonRateThrottle):
    rate = "3/5min"


@extend_schema(
    request=PasswordResetRequestSerializer,
    responses=DetailSerializer,
    auth=[],
)
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([PasswordResetAnonThrottle])
def password_reset_request_view(request):
    serializer = PasswordResetRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    email = serializer.validated_data["email"]
    try:
        user = User.objects.get(email__iexact=email)
    except User.DoesNotExist:
        return Response({"detail": "If this email exists, a reset link has been sent."})

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    reset_url = f"{request.scheme}://{request.get_host()}/reset-password/{uid}/{token}/"

    html = render_to_string(
        "accounts/password_reset_email.html", {"reset_url": reset_url, "user": user}
    )
    send_mail("Password Reset", "", None, [email], html_message=html, fail_silently=False)
    logger.info("password reset requested: %s", email)
    return Response({"detail": "If this email exists, a reset link has been sent."})


@extend_schema(
    request=PasswordResetConfirmSerializer,
    responses={
        200: DetailSerializer,
        400: OpenApiResponse(description="Invalid or expired reset link."),
    },
    auth=[],
)
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([PasswordResetAnonThrottle])
def password_reset_confirm_view(request):
    serializer = PasswordResetConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        uid = force_str(urlsafe_base64_decode(serializer.validated_data["uid"]))
        user = User.objects.get(pk=uid)
    except (User.DoesNotExist, ValueError, TypeError, OverflowError):
        return Response({"detail": "Invalid reset link."}, status=status.HTTP_400_BAD_REQUEST)
    if not default_token_generator.check_token(user, serializer.validated_data["token"]):
        return Response(
            {"detail": "Invalid or expired reset link."}, status=status.HTTP_400_BAD_REQUEST
        )
    user.set_password(serializer.validated_data["new_password"])
    user.save(update_fields=["password"])
    logger.info("password reset completed: %s", user.email)
    return Response({"detail": "Password has been reset."})


# --- Email Verification ---


@extend_schema(request=None, responses=DetailSerializer)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def email_verify_send_view(request):
    from django.core.mail import send_mail

    token = default_token_generator.make_token(request.user)
    uid = urlsafe_base64_encode(force_bytes(request.user.pk))
    verify_url = f"{request.scheme}://{request.get_host()}/verify-email/{uid}/{token}/"
    html = render_to_string(
        "accounts/email_verification_email.html", {"verify_url": verify_url, "user": request.user}
    )
    send_mail(
        "Verify your email", "", None, [request.user.email], html_message=html, fail_silently=False
    )
    logger.info("verification email sent: %s", request.user.email)
    return Response({"detail": "Verification email sent."})


@extend_schema(
    request=EmailVerifyConfirmSerializer,
    responses={
        200: DetailSerializer,
        400: OpenApiResponse(description="Invalid or expired verification link."),
    },
    auth=[],
)
@api_view(["POST"])
@permission_classes([AllowAny])
def email_verify_confirm_view(request):
    uid = request.data.get("uid")
    token = request.data.get("token")
    if not uid or not token:
        return Response({"detail": "uid and token required."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        pk = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(pk=pk)
    except (User.DoesNotExist, ValueError, TypeError, OverflowError):
        return Response(
            {"detail": "Invalid verification link."}, status=status.HTTP_400_BAD_REQUEST
        )
    if not default_token_generator.check_token(user, token):
        return Response(
            {"detail": "Invalid or expired verification link."}, status=status.HTTP_400_BAD_REQUEST
        )
    user.email_verified = True
    user.save(update_fields=["email_verified"])
    logger.info("email verified: %s", user.email)
    return Response({"detail": "Email verified."})
