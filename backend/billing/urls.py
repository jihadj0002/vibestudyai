from django.urls import path

from . import views

urlpatterns = [
    path("wallet/", views.wallet_view, name="billing-wallet"),
    path("usage/", views.usage_view, name="billing-usage"),
    path("transactions/", views.transactions_view, name="billing-transactions"),
    path("plans/", views.plans_view, name="billing-plans"),
    path("subscription/", views.subscription_view, name="billing-subscription"),
]
