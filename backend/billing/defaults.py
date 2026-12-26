"""Default billing catalogue used by migrations and lazy account setup."""

from decimal import Decimal

FREE_PLAN_CODE = "free"
DEFAULT_RESERVATION_MAX_TOKENS = 2048
DEFAULT_GUEST_CHAT_LIMIT = 3

DEFAULT_PLANS = [
    {
        "code": FREE_PLAN_CODE,
        "name": "Free",
        "monthly_credits": Decimal("500"),
        "price_bdt": Decimal("0"),
        "max_power": "medium",
        "features": ["Chat with low and medium AI power", "Monthly free credits"],
        "is_default": True,
        "is_active": True,
        "sort_order": 0,
    },
    {
        "code": "starter",
        "name": "Starter",
        "monthly_credits": Decimal("2000"),
        "price_bdt": Decimal("499"),
        "max_power": "high",
        "features": ["High AI power", "2,000 monthly credits", "Priority routing"],
        "is_default": False,
        "is_active": True,
        "sort_order": 10,
    },
    {
        "code": "pro",
        "name": "Pro",
        "monthly_credits": Decimal("6000"),
        "price_bdt": Decimal("1299"),
        "max_power": "high",
        "features": ["High AI power", "6,000 monthly credits", "Priority routing"],
        "is_default": False,
        "is_active": True,
        "sort_order": 20,
    },
]
