import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="core.tasks.sample_task")
def sample_task(x: int, y: int) -> int:
    result = x + y
    logger.info("sample_task ran: %s + %s = %s", x, y, result)
    return result


@shared_task(name="core.tasks.heartbeat")
def heartbeat() -> dict:
    logger.info("celery heartbeat")
    return {"status": "ok"}
