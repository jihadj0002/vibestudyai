from django.core.management.base import BaseCommand

from ai_engine.seeding import seed_gateway


class Command(BaseCommand):
    help = "Seed AI gateway models, routes and config (mock when no OpenRouter keys)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--provider",
            choices=["auto", "mock", "openrouter"],
            default="auto",
            help="Route provider to seed (auto uses openrouter when keys are configured).",
        )
        parser.add_argument(
            "--keep-embedding",
            action="store_true",
            help="Do not replace GatewayConfig.embedding_model.",
        )

    def handle(self, *args, **options):
        summary = seed_gateway(
            provider=options["provider"],
            set_embedding=not options["keep_embedding"],
        )
        self.stdout.write(
            self.style.SUCCESS(
                "Seeded AI gateway: provider={provider} models={models} "
                "routes={routes} embedding_model={embedding_model}".format(**summary)
            )
        )
