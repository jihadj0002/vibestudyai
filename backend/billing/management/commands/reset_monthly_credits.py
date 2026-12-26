from django.core.management.base import BaseCommand

from billing.services import reset_due_subscriptions


class Command(BaseCommand):
    help = "Reset monthly free credits for active subscriptions whose period has ended."

    def handle(self, *args, **options):
        count = reset_due_subscriptions()
        self.stdout.write(f"Reset {count} subscription(s).")
