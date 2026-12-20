"""BuildWise account and project API for the same-origin Vercel portals."""
import json
import os
from datetime import timedelta
from pathlib import Path
from urllib.parse import unquote, urlsplit

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = False
ALLOWED_HOSTS = ["buildwisely-ecru.vercel.app", "testserver"] + [
    os.environ[key] for key in ("VERCEL_URL", "VERCEL_PROJECT_PRODUCTION_URL")
    if os.environ.get(key)
]
ROOT_URLCONF = "portal_urls"
AUTH_USER_MODEL = "authentication.CustomUser"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "UTC"
# New accounts wait for an admin. Accounts created before this rule stay active.
REQUIRE_SIGNUP_APPROVAL = True
STORAGES = {
    "default": {"BACKEND": "portal_files.BlobStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
DATA_UPLOAD_MAX_MEMORY_SIZE = 4 * 1024 * 1024  # BOQ imports and signatures
# Cost checks use an Ollama server that Vercel can reach. Without one the client sees that checks are not set up.
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "")
OLLAMA_API_KEY = os.environ.get("OLLAMA_API_KEY", "")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")
PROJECT_APPS = json.loads(Path(__file__).with_name("project_apps.json").read_text())
INSTALLED_APPS = [
    "django.contrib.auth", "django.contrib.contenttypes", "rest_framework",
    "rest_framework_simplejwt.token_blacklist", "django_filters",
    "apps.authentication", "apps.notifications", *("apps." + name for name in PROJECT_APPS),
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation." + validator}
    for validator in ("MinimumLengthValidator", "CommonPasswordValidator", "NumericPasswordValidator")
]
REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser", "rest_framework.parsers.MultiPartParser"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend", "rest_framework.filters.SearchFilter"],
    "DEFAULT_PAGINATION_CLASS": "core.pagination.StandardResultsSetPagination",
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.AnonRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"anon": "60/hour"},
}
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    # Tokens stop working as soon as the account's password changes.
    "CHECK_REVOKE_TOKEN": True,
}

if os.getenv("BUILDWISE_LOCAL_TEST") == "1" and not os.getenv("VERCEL"):
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
    ALLOWED_HOSTS += ["127.0.0.1", "localhost"]
else:
    db = urlsplit(os.environ["DATABASE_URL"])
    if db.scheme not in ("postgres", "postgresql") or not db.hostname:
        raise ValueError("A Postgres connection is required.")
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": db.hostname, "PORT": db.port or 5432,
        "NAME": unquote(db.path.lstrip("/")), "USER": unquote(db.username),
        "PASSWORD": unquote(db.password), "OPTIONS": {"sslmode": "require", "connect_timeout": 10},
        "DISABLE_SERVER_SIDE_CURSORS": True,
    }}
