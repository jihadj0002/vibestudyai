from django.db import migrations


def seed_gateway_data(apps, schema_editor):
    from ai_engine.seeding import seed_gateway

    seed_gateway(
        provider="mock",
        model_classes=(
            apps.get_model("ai_engine", "AIModel"),
            apps.get_model("ai_engine", "ModelRoute"),
            apps.get_model("ai_engine", "ModelRouteFallback"),
            apps.get_model("ai_engine", "GatewayConfig"),
        ),
    )


class Migration(migrations.Migration):
    dependencies = [
        ("ai_engine", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_gateway_data, migrations.RunPython.noop),
    ]
