from decimal import Decimal

from django.db import migrations


PLAN_ROWS = [
    {
        "code": "free",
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


def seed_plans(apps, schema_editor):
    Plan = apps.get_model("billing", "Plan")
    for row in PLAN_ROWS:
        Plan.objects.get_or_create(code=row["code"], defaults=row)


def unseed_plans(apps, schema_editor):
    Plan = apps.get_model("billing", "Plan")
    Plan.objects.filter(code__in=[row["code"] for row in PLAN_ROWS]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("billing", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_plans, unseed_plans),
    ]
