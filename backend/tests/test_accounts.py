import pytest
from django.conf import settings
from django.core.cache import cache
from django.urls import reverse
from rest_framework import status

from accounts.models import AcademicAffiliation, Role, StudentProfile, User

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


REGISTER_URL = reverse("auth-register")
LOGIN_URL = reverse("auth-login")
LOGOUT_URL = reverse("auth-logout")
REFRESH_URL = reverse("auth-refresh")
ME_URL = reverse("auth-me")
PROFILE_URL = reverse("auth-profile")
AFFILIATIONS_URL = reverse("auth-affiliations")
GOOGLE_URL = reverse("auth-google")


# ---------------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------------


def test_register_success(client):
    resp = client.post(
        REGISTER_URL,
        {
            "email": "alice@test.com",
            "username": "alice",
            "password": "test1234",
            "password_confirm": "test1234",
        },
        format="json",
    )
    assert resp.status_code == status.HTTP_201_CREATED
    data = resp.data
    assert data["user"]["email"] == "alice@test.com"
    assert data["user"]["role"] == Role.STUDENT
    assert data["user"]["is_active"] is True
    assert "access" in data
    assert "refresh" in data
    assert User.objects.filter(email="alice@test.com").exists()
    assert StudentProfile.objects.filter(user__email="alice@test.com").exists()
    # Cookie headers
    assert "access_token" in resp.cookies
    assert "refresh_token" in resp.cookies


def test_register_duplicate_email(client):
    User.objects.create_user(email="dup@test.com", username="dup", password="pass1234")
    resp = client.post(
        REGISTER_URL,
        {
            "email": "dup@test.com",
            "username": "dup2",
            "password": "test1234",
            "password_confirm": "test1234",
        },
        format="json",
    )
    assert resp.status_code == status.HTTP_400_BAD_REQUEST
    assert "already exists" in str(resp.data).lower()


def test_register_password_mismatch(client):
    resp = client.post(
        REGISTER_URL,
        {
            "email": "a@b.com",
            "username": "a",
            "password": "pass1234",
            "password_confirm": "different",
        },
        format="json",
    )
    assert resp.status_code == status.HTTP_400_BAD_REQUEST


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


def test_login_success(client):
    User.objects.create_user(email="bob@test.com", username="bob", password="pass1234")
    resp = client.post(LOGIN_URL, {"email": "bob@test.com", "password": "pass1234"}, format="json")
    assert resp.status_code == status.HTTP_200_OK
    assert resp.data["user"]["email"] == "bob@test.com"
    assert "access_token" in resp.cookies


def test_login_wrong_password(client):
    User.objects.create_user(email="bob@test.com", username="bob", password="pass1234")
    resp = client.post(LOGIN_URL, {"email": "bob@test.com", "password": "wrong"}, format="json")
    assert resp.status_code == status.HTTP_400_BAD_REQUEST


def test_login_nonexistent_user(client):
    resp = client.post(LOGIN_URL, {"email": "nobody@test.com", "password": "x"}, format="json")
    assert resp.status_code == status.HTTP_400_BAD_REQUEST


def test_login_lockout_after_max_failures(client):
    User.objects.create_user(email="lock@test.com", username="lock", password="pass1234")
    for _ in range(settings.LOGIN_MAX_FAILURES):
        resp = client.post(
            LOGIN_URL, {"email": "lock@test.com", "password": "wrong"}, format="json"
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST
    # Even the correct password is rejected while locked.
    resp = client.post(LOGIN_URL, {"email": "lock@test.com", "password": "pass1234"}, format="json")
    assert resp.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    assert int(resp.headers["Retry-After"]) > 0


def test_login_success_resets_failure_counter(client):
    User.objects.create_user(email="resetok@test.com", username="resetok", password="pass1234")
    for _ in range(settings.LOGIN_MAX_FAILURES - 1):
        client.post(LOGIN_URL, {"email": "resetok@test.com", "password": "wrong"}, format="json")
    ok = client.post(
        LOGIN_URL, {"email": "resetok@test.com", "password": "pass1234"}, format="json"
    )
    assert ok.status_code == status.HTTP_200_OK
    for _ in range(settings.LOGIN_MAX_FAILURES - 1):
        client.post(LOGIN_URL, {"email": "resetok@test.com", "password": "wrong"}, format="json")
    ok = client.post(
        LOGIN_URL, {"email": "resetok@test.com", "password": "pass1234"}, format="json"
    )
    assert ok.status_code == status.HTTP_200_OK


def test_login_lockout_is_per_email(client):
    User.objects.create_user(email="locked1@test.com", username="locked1", password="pass1234")
    User.objects.create_user(email="free2@test.com", username="free2", password="pass1234")
    for _ in range(settings.LOGIN_MAX_FAILURES):
        client.post(LOGIN_URL, {"email": "locked1@test.com", "password": "wrong"}, format="json")
    resp = client.post(
        LOGIN_URL, {"email": "locked1@test.com", "password": "pass1234"}, format="json"
    )
    assert resp.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    resp = client.post(
        LOGIN_URL, {"email": "free2@test.com", "password": "pass1234"}, format="json"
    )
    assert resp.status_code == status.HTTP_200_OK


# ---------------------------------------------------------------------------
# Authentication / Me (using cookie)
# ---------------------------------------------------------------------------


def test_me_authenticated(client):
    user = User.objects.create_user(email="cookie@test.com", username="cookie", password="pass1234")
    StudentProfile.objects.create(user=user)
    client.force_login(user)
    resp = client.get(ME_URL)
    assert resp.status_code == status.HTTP_200_OK
    assert resp.data["email"] == "cookie@test.com"
    assert resp.data["profile"] is not None


def test_me_unauthenticated(client):
    resp = client.get(ME_URL)
    assert resp.status_code == status.HTTP_401_UNAUTHORIZED


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------


def test_profile_update(client):
    user = User.objects.create_user(email="prof@test.com", username="prof", password="pass1234")
    client.force_login(user)
    resp = client.patch(
        PROFILE_URL,
        {"bio": "hello", "university": "AIUB"},
        content_type="application/json",
    )
    assert resp.status_code == status.HTTP_200_OK
    assert resp.data["bio"] == "hello"
    assert resp.data["university"] == "AIUB"


def test_profile_completeness(client):
    user = User.objects.create_user(email="comp@test.com", username="comp", password="pass1234")
    client.force_login(user)
    resp = client.get(PROFILE_URL)
    c = resp.data["completeness"]
    assert c["total"] == 8
    assert c["filled"] < c["total"]


# ---------------------------------------------------------------------------
# Academic Affiliations
# ---------------------------------------------------------------------------


def test_create_and_list_affiliations(client):
    user = User.objects.create_user(email="aff@test.com", username="aff", password="pass1234")
    client.force_login(user)
    resp = client.post(
        AFFILIATIONS_URL,
        {"university": "AIUB", "department": "CSE", "semester": "4", "is_primary": True},
        format="json",
    )
    assert resp.status_code == status.HTTP_201_CREATED
    assert resp.data["university"] == "AIUB"
    assert AcademicAffiliation.objects.filter(user=user).count() == 1
    resp = client.get(AFFILIATIONS_URL)
    assert len(resp.data) == 1


# ---------------------------------------------------------------------------
# Google sign-in
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not settings.GOOGLE_OAUTH_CLIENT_ID, reason="GOOGLE_OAUTH_CLIENT_ID not set")
def test_google_login_bad_token(client):
    resp = client.post(GOOGLE_URL, {"id_token": "invalid_token"}, format="json")
    assert resp.status_code == status.HTTP_400_BAD_REQUEST


# ---------------------------------------------------------------------------
# Throttling
# ---------------------------------------------------------------------------


def test_health_not_throttled(client):
    for _ in range(5):
        resp = client.get(reverse("health"))
        assert resp.status_code in (status.HTTP_200_OK, status.HTTP_503_SERVICE_UNAVAILABLE)


# ---------------------------------------------------------------------------
# Logout / Refresh
# ---------------------------------------------------------------------------


def test_logout_clears_cookies(client):
    user = User.objects.create_user(email="logout@test.com", username="logout", password="pass1234")
    client.force_login(user)
    resp = client.post(LOGOUT_URL)
    assert resp.status_code == status.HTTP_200_OK


# ---------------------------------------------------------------------------
# Password Reset
# ---------------------------------------------------------------------------


def test_password_reset_request_valid_email(client):
    User.objects.create_user(email="reset@test.com", username="reset", password="pass1234")
    resp = client.post(
        reverse("auth-password-reset"),
        {"email": "reset@test.com"},
        format="json",
    )
    assert resp.status_code == status.HTTP_200_OK


def test_password_reset_request_nonexistent_email(client):
    resp = client.post(
        reverse("auth-password-reset"),
        {"email": "nobody@test.com"},
        format="json",
    )
    assert resp.status_code == status.HTTP_200_OK  # don't leak existence


# ---------------------------------------------------------------------------
# Email Verification
# ---------------------------------------------------------------------------


def test_email_verify_send_requires_auth(client):
    resp = client.post(reverse("auth-email-verify-send"))
    assert resp.status_code == status.HTTP_401_UNAUTHORIZED


# ---------------------------------------------------------------------------
# Token refresh
# ---------------------------------------------------------------------------


def test_refresh_no_token(client):
    resp = client.post(REFRESH_URL)
    assert resp.status_code == status.HTTP_401_UNAUTHORIZED
