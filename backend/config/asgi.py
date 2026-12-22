import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("APP_ENV", "local")
app_env = os.environ["APP_ENV"]
os.environ.setdefault("DJANGO_SETTINGS_MODULE", f"config.settings.{app_env}")

application = get_asgi_application()
