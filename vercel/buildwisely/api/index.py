import os
import json
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "portal_settings")
ready = os.environ.get("DATABASE_URL") or os.environ.get("BUILDWISE_LOCAL_TEST") == "1"
django_app = get_wsgi_application() if ready else None


def app(environ, start_response):
    if django_app is not None:
        return django_app(environ, start_response)
    start_response("503 Service Unavailable", [("Content-Type", "application/json")])
    return [json.dumps({"detail": "Account registration and sign-in are temporarily unavailable."}).encode()]
