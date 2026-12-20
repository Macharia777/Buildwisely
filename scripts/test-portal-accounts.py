"""Exercise the same Django views deployed to Vercel without storing real accounts."""
import os
from pathlib import Path
import secrets
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vercel" / "buildwisely"))
os.environ["BUILDWISE_LOCAL_TEST"] = "1"
os.environ["DJANGO_SECRET_KEY"] = secrets.token_urlsafe(48)
os.environ["DJANGO_SETTINGS_MODULE"] = "portal_settings"
if os.environ.get("VERCEL") or os.environ.get("DATABASE_URL"):
    raise SystemExit("Run this test outside the production environment.")

import django
django.setup()
from django.core.management import call_command
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

call_command("migrate", interactive=False, verbosity=0)
client = APIClient()
from rest_framework_simplejwt.tokens import RefreshToken
owner = get_user_model().objects.create_user(email="admin@example.invalid", role="ADMIN", is_staff=True, password="x")
admin = APIClient()
admin.credentials(HTTP_AUTHORIZATION="Bearer " + str(RefreshToken.for_user(owner).access_token))
password = secrets.token_urlsafe(20)
base = {"first_name": "Test", "last_name": "User", "password": password}
for role in ("CLIENT", "MANAGER", "ARCHITECT"):
    email = role.lower() + "@example.invalid"
    fields = dict(base, role=role, email=email)
    response = client.post("/api/auth/register/", fields, format="json")
    assert response.status_code == 201 and response.data["pending_approval"] and "access" not in response.data
    credentials = {"email": email, "password": password}
    assert "waiting" in str(client.post("/api/auth/login/", credentials, format="json").data)
    pending = admin.get("/api/users/?account_status=PENDING").data["results"]
    assert [row["email"] for row in pending] == [email]
    status_url = f"/api/users/{pending[0]['id']}/set-status/"
    assert client.post(status_url, {"account_status": "ACTIVE"}, format="json").status_code == 401
    assert admin.post(status_url, {"account_status": "ACTIVE"}, format="json").status_code == 200
    assert client.post("/api/auth/register/", fields, format="json").status_code == 400
    login = client.post("/api/auth/login/", {"email": email, "password": password}, format="json")
    assert login.status_code == 200 and login.data["user"]["role"] == role
    assert "password" not in login.data["user"]
    signed_in = {"HTTP_AUTHORIZATION": "Bearer " + login.data["access"]}
    projects = client.get("/api/projects/", **signed_in)
    assert projects.status_code == 200 and not projects.data
    for path in ("", "clients/", "managers/", "events/", "summary/"):
        assert client.get("/api/users/" + path, **signed_in).status_code == 403, path
    refresh = client.post("/api/auth/token/refresh/", {"refresh": login.data["refresh"]}, format="json")
    assert refresh.status_code == 200 and refresh.data["access"]
    print(role, "registration, approval, login, portfolio, duplicate validation and refresh passed")
assert client.get("/api/projects/").status_code == 401
assert client.post("/api/auth/register/", dict(base, role="ADMIN", email="test@example.invalid"), format="json").status_code == 400
assert get_user_model().objects.count() == 4
assert client.get("/api/public/stats/").status_code == 200
print("Private portfolios and restricted administration passed")
