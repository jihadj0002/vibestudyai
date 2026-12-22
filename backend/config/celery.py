import os

from celery import Celery

os.environ.setdefault("APP_ENV", "local")
app_env = os.environ["APP_ENV"]
os.environ.setdefault("DJANGO_SETTINGS_MODULE", f"config.settings.{app_env}")

app = Celery("vibestudyai")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
