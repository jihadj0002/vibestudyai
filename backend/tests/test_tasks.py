from config.settings.base import redis_available
from core.tasks import heartbeat, sample_task


def test_sample_task_adds():
    assert sample_task(2, 3) == 5


def test_sample_task_apply_eager():
    result = sample_task.apply(args=[10, 32])
    assert result.get() == 42


def test_heartbeat_task():
    result = heartbeat.apply()
    assert result.get() == {"status": "ok"}


def test_redis_available_none():
    assert redis_available(None) is False


def test_redis_available_unreachable():
    assert redis_available("redis://127.0.0.1:6390/0", timeout=0.1) is False
