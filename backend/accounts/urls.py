from django.urls import path

from . import views

urlpatterns = [
    path("register/", views.register_view, name="auth-register"),
    path("login/", views.login_view, name="auth-login"),
    path("logout/", views.logout_view, name="auth-logout"),
    path("refresh/", views.refresh_view, name="auth-refresh"),
    path("me/", views.me_view, name="auth-me"),
    path("profile/", views.profile_view, name="auth-profile"),
    path("affiliations/", views.affiliations_view, name="auth-affiliations"),
    path("affiliations/<int:pk>/", views.affiliation_detail_view, name="auth-affiliation-detail"),
    path("google/", views.google_login_view, name="auth-google"),
    path("password-reset/", views.password_reset_request_view, name="auth-password-reset"),
    path(
        "password-reset/confirm/",
        views.password_reset_confirm_view,
        name="auth-password-reset-confirm",
    ),
    path("email-verify/send/", views.email_verify_send_view, name="auth-email-verify-send"),
    path(
        "email-verify/confirm/", views.email_verify_confirm_view, name="auth-email-verify-confirm"
    ),
]
