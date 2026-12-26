from celery import shared_task

from .services import reset_due_subscriptions


@shared_task(name="billing.tasks.reset_monthly_credits")
def reset_monthly_credits() -> dict:
    count = reset_due_subscriptions()
    return {"reset": count}
