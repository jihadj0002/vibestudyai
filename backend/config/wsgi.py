import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("APP_ENV", "local")
app_env = os.environ["APP_ENV"]
os.environ.setdefault("DJANGO_SETTINGS_MODULE", f"config.settings.{app_env}")

application = get_wsgi_application()
