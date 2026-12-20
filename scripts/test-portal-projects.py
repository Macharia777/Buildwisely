"""Exercise the deployed project routes in a fresh, isolated database."""
import os
from pathlib import Path
import secrets
import sys

if os.environ.get("VERCEL") or os.environ.get("DATABASE_URL"):
    raise SystemExit("Run locally without production settings.")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vercel" / "buildwisely"))
os.environ.update(BUILDWISE_LOCAL_TEST="1", DJANGO_SECRET_KEY=secrets.token_urlsafe(48),
                  DJANGO_SETTINGS_MODULE="portal_settings")

import django
django.setup()
from django.core.management import call_command
from rest_framework.test import APIClient
from apps.authentication.models import CustomUser
from rest_framework_simplejwt.tokens import RefreshToken

call_command("check")
call_command("migrate", interactive=False, verbosity=0)


def account(name, role="MANAGER"):
    user = CustomUser.objects.create_user(email=f"{name}@example.invalid", role=role)
    api = APIClient()
    api.credentials(HTTP_AUTHORIZATION="Bearer " + str(RefreshToken.for_user(user).access_token))
    return user, api


def post(path, data, expected=201, api=None):
    result = (api or manager).post(path, data, format="json")
    assert result.status_code == expected, (path, result.status_code, result.content[:500])
    return result.json()


owner, manager = account("manager")
stranger, other = account("other")
customer, client = account("client", "CLIENT")
designer, architect = account("architect", "ARCHITECT")
projects = "/api/projects/"
draft = dict(name="Test project", location="Nairobi", start_date="2026-03-01",
             expected_end_date="2027-03-01", total_budget=125000, manager=str(stranger.pk),
             status="IN_PROGRESS", client=str(customer.pk))
post(projects, draft, 400, client)  # A client must say who will run it.
post(projects, draft, 403, architect)
post(projects, dict(draft, client_email="missing@example.invalid"), 400)
post(projects, dict(draft, expected_end_date="2025-01-01"), 400)
pid = post(projects, draft)["id"]
base = projects + pid + "/"
detail = manager.get(base).json()
assert detail["manager"] == str(owner.pk) and detail["client"] is None and detail["status"] == "DRAFT"
assert not other.get(projects).json() and not client.get(projects).json()
assert other.get(base).status_code == 404
assert manager.patch(base, {"manager": str(stranger.pk)}, format="json").status_code == 403
assert manager.get("/api/users/clients/").status_code == 403
print("Private drafts, validation and manager ownership passed")

modules = ("phases milestones boq budget/items budget/expenses labourers sign-ins wages wages/totals "
           "materials materials/purchase-total grns certificates payments qa-checklists risks subcontractors "
           "site-reports design-reviews contracts communications overheads program-tasks program-tasks/all-dependencies "
           "near-misses accidents ppe variations variations/approved-total documents media").split()
for module in modules:
    url = base + module + "/"
    response = manager.get(url)
    assert response.status_code == 200, (url, response.status_code, response.content[:300])
    assert other.get(url).status_code == 404, url
    assert APIClient().get(url).status_code == 401, url
print(len(modules), "workspace requests and isolation checks passed")

labourer = post(base + "labourers/", dict(name="Sample", labour_type="CONSTRUCTION"))
entry = dict(labourer=labourer["id"], date="2026-03-15", signed_in=True)
post(base + "sign-ins/", entry)
post(base + "sign-ins/", entry, 400)
assert manager.get(base + "sign-ins/").json()[0]["labourer_name"] == "Sample"
boq = dict(item_description="Concrete", unit="m3", estimated_quantity=10, unit_rate=500)
item = post(base + "boq/", boq)
assert item["total_estimated_cost"] == 5000
material = post(base + "materials/", {"name": "Cement", "unit": "bag"})
stock = base + "materials/" + material["id"] + "/"
allocation = dict(boq_item=item["id"], allocated_quantity=10)
post(stock + "allocations/", allocation)
post(stock + "movements/", dict(movement_type="IN", quantity=5, unit_cost=100, movement_date="2026-03-15"))
assert manager.get(stock).json()["balance"] == 5
assert manager.get(stock).json()["total_required_quantity"] == 10
assert manager.patch(stock, {"name": "Portland cement"}, format="json").status_code == 200
post(base + "boq/bulk-import/", {"items": [dict(boq, item_description="x" * 1024)] * 35})
assert len(manager.get(base + "boq/").json()) == 36
print("Labour, sign-ins, BOQ import, allocations and stock movements passed")

second = projects + post(projects, dict(draft, client_email=customer.email))["id"] + "/"
second_mat = post(second + "materials/", {"name": "Stone", "unit": "ton"})
post(second + "sign-ins/", entry, 400)
post(second + "materials/" + second_mat["id"] + "/allocations/", allocation, 400)
post(second + "materials/" + material["id"] + "/allocations/", allocation, 404)
post(base + "materials/", {"name": "X", "unit": "bag"}, 404, other)
post(base + "submit_budget/", {}, 400)
post(base + "link-client/", {"client_email": customer.email}, 404, other)
post(base + "link-client/", {"client_email": customer.email}, 200)
post(base + "link-client/", {"client_email": customer.email}, 400)
assert len(client.get(projects).json()) == 2
assert architect.get(base + "boq/").status_code == 404
post(base + "link-architect/", {"architect_email": designer.email}, 404, other)
post(base + "link-architect/", {"architect_email": customer.email}, 400)
post(base + "link-architect/", {"architect_email": designer.email}, 200)
for api in (client, architect):
    assert api.get(base + "boq/").json()[0]["id"] == item["id"]
    post(base + "boq/", boq, 403, api)
    assert api.get(base + "labourers/").status_code == 403
    assert api.get(base + "materials/").status_code == 403
post(base + "budget/items/", dict(item_name="Labour", category="Labour", budgeted_amount=1000))
post(base + "submit_budget/", {}, 200)
post(base + "approve_budget/", {}, 403)
approved = post(base + "approve_budget/", {}, 200, client)
assert approved["manager"] == str(owner.pk) and approved["client"] == str(customer.pk)
assert post(base + "start_project/", {}, 200)["status"] == "IN_PROGRESS"
print("Related records, assigned client and architect permissions, budget approval passed")

# Approvals after the budget is approved
late = post(base + "budget/items/", dict(item_name="Gate", category="Other", budgeted_amount=200))
late_url = base + "budget/items/" + late["id"] + "/"
post(late_url + "submit-for-approval/", {}, 200)
post(late_url + "approve/", {}, 403)
post(late_url + "approve/", {}, 200, client)
cost = dict(budget_item=late["id"], description="Deposit", amount=150, expense_date="2026-03-20")
assert post(base + "budget/expenses/", cost)["approval_status"] == "ACCEPTED"
over = post(base + "budget/expenses/", cost)
assert over["approval_status"] == "PENDING"
post(base + "budget/expenses/" + over["id"] + "/approve/", {}, 200, client)
summary = client.get(base + "cost-summary/").json()
assert summary["budget"]["total"] == 1200 and summary["actual"]["recorded_costs"] == 300
assert architect.get(base + "cost-summary/").status_code == 403
assert other.get(base + "cost-summary/").status_code == 404
print("Late budget items and overspend reach the client")

# The Blob service, replaced by a dictionary
import io
from PIL import Image
from types import SimpleNamespace
from django.core.files.uploadedfile import SimpleUploadedFile
from vercel.blob import BlobNotFoundError, sync as blob
stored = {}
def put_blob(name, body, **options):
    assert options["access"] == "private" and options["add_random_suffix"]
    stem, ext = name.rsplit(".", 1)
    stored[f"{stem}-{secrets.token_hex(15)}.{ext}"] = bytes(body)
    return SimpleNamespace(pathname=list(stored)[-1])
blob.put_blob = put_blob
blob.get_blob = lambda name, access: SimpleNamespace(body=stored[name])

# Site location and photos
site = dict(site_latitude="-1.286400", site_longitude="36.817200", site_radius_m=200)
assert manager.patch(base + "set-site-location/", site, format="json").status_code == 403
assert client.patch(base + "set-site-location/", site, format="json").status_code == 200
assert manager.get(base).json()["site_radius_m"] == 200
os.environ["BLOB_READ_WRITE_TOKEN"] = "test"
def snap(api=None, **data):
    body = io.BytesIO()
    Image.new("RGB", (8, 8)).save(body, "JPEG")
    result = (api or manager).post(base + "media/images/", {
        "file": SimpleUploadedFile("a.jpg", body.getvalue(), "image/jpeg"), "boq_item": item["id"], **data}, format="multipart")
    assert result.status_code == 201, result.content
    return result.json()
live = dict(captured_live="true", latitude="-1.286500", longitude="36.817200", accuracy_m="12")
assert snap()["proof_status"] == "NO_LOCATION"
assert snap(**dict(live, latitude="-1.3"))["proof_status"] == "OFF_SITE"
on_site = snap(**live)
assert on_site["proof_status"] == "VERIFIED"
print("Photos are labelled from the live location")

# BOQ at 60% means certificate 3
milestones = client.get(base + "milestones/").json()
assert [float(m["target_percent"]) for m in milestones] == [20, 40, 60, 80, 100]
cert = post(base + "certificates/", dict(milestone=milestones[2]["id"], retention_percent=10))
step = base + "certificates/" + cert["id"] + "/advance-status/"
rows = manager.get(base + "boq/").json()
def progress(share):
    for row in rows:
        assert manager.patch(base + "boq/" + row["id"] + "/", {"actual_quantity": round(10 * share, 2)}, format="json").status_code == 200
progress(0.59)
post(step, {}, 400)
progress(0.6)
post(step, {}, 400)  # No site photo yet.
post(base + "certificates/" + cert["id"] + "/photos/", {"photo": on_site["id"]}, 200)
for actor, others, result in ((manager, (client, architect), "SUBMITTED"), (architect, (manager, client), "CERTIFIED"),
                              (client, (manager, architect), "APPROVED")):
    for wrong in others:
        post(step, {}, 403, wrong)
    assert post(step, {}, 200, actor)["status"] == result
due = 5000 * len(rows) * 0.6 * 0.9
post(step, {}, 400)  # Nobody can simply mark it paid.
assert client.put(base + "payment-details/", {"payment_details": "Till 1"}, format="json").status_code == 403
assert manager.put(base + "payment-details/", {"payment_details": "Till 1"}, format="json").status_code == 200
assert client.get(base + "payment-details/").json()["payment_details"] == "Till 1"
assert architect.get(base + "payment-details/").status_code == 403
assert client.get(base + "cost-summary/").json()["waiting_for_client"]["payments"] == 1
money = base + "certificates/" + cert["id"] + "/payments/"
first = dict(amount=10000, method="MPESA", reference="QWE123", paid_on="2026-03-25")
post(money, first, 403)
waiting = post(money, first, 200, client)["payments"][-1]["id"]
post(money + waiting + "/confirm/", {}, 403, client)
assert post(money + waiting + "/confirm/", {}, 200)["status"] == "APPROVED"
post(money, dict(first, amount=1), 400, client)  # Same reference.
last = post(money, dict(first, amount=due - 10000, method="BANK", reference="B1"), 200, client)["payments"][-1]["id"]
assert post(money + last + "/confirm/", {}, 200)["status"] == "PAID"
assert client.get(base + "cost-summary/").json()["paid"] == due
review = post(base + "cost-reviews/", {}, 200, client)  # Works without an Ollama server.
assert review["ai"] is False and review["latest"] and not review["latest"]["failed"]
assert manager.get(base + "cost-reviews/").status_code == 403
print("Certificate 3 opens at 60%, needs a site photo, and is paid once both sides confirm")

# Uploads
category = client.get("/api/documents/categories/").json()
category = (category if isinstance(category, list) else category["results"])[0]["id"]
def upload(api, size=100, name="plan.pdf"):
    return api.post(base + "documents/upload/", {"title": "Plan", "category": category, "shared_with_client": "true",
                                                 "file": SimpleUploadedFile(name, b"x" * size)}, format="multipart")
os.environ.pop("BLOB_READ_WRITE_TOKEN", None)
assert upload(client).status_code == 400
os.environ["BLOB_READ_WRITE_TOKEN"] = "test"
assert upload(other).status_code == 404
assert upload(client, name="page.html").status_code == 400
assert upload(client, size=4 * 1024 * 1024 + 1).status_code == 400
assert upload(manager, name="internal " + "x" * 80 + ".pdf").status_code == 201
made = upload(client)
assert made.status_code == 201, made.content
shared = client.get(base + "documents/").json()
assert len(shared) == 1 and len(manager.get(base + "documents/").json()) == 2
link = shared[0]["file"].replace("http://testserver", "")
opened = APIClient().get(link)
assert opened.status_code == 200 and opened.content == b"x" * 100 and opened["Content-Type"] == "application/pdf"
assert APIClient().get(link[:-3] + "xx/").status_code == 404
photo = client.post(base + "media/images/", {"file": SimpleUploadedFile("a.svg", b"<svg/>")}, format="multipart")
assert photo.status_code == 201, photo.content
opened = APIClient().get(photo.json()["file_url"].replace("http://testserver", ""))
assert opened["Content-Disposition"].startswith("attachment")
print("Uploads are private, limited to 4 MB and opened with signed links")

# Self-managed and hybrid projects started by the client
own = projects + post(projects, dict(draft, management_route="SELF"), 201, client)["id"] + "/"
detail = client.get(own).json()
assert (detail["manager"], detail["client"], detail["management_route"]) == (None, str(customer.pk), "SELF")
assert manager.get(own).status_code == 404 and other.get(own).status_code == 404
for module in modules:
    assert client.get(own + module + "/").status_code == 200, module
post(own + "budget/items/", dict(item_name="Walls", category="Other", budgeted_amount=100), 201, client)
assert post(own + "submit_budget/", {}, 200, client)["budget_approval_status"] == "APPROVED"
assert client.patch(own + "set-management-route/", {"management_route": "CONTRACTOR"}, format="json").status_code == 400
post("/api/messages/conversations/create/", {"project_id": own.split("/")[-2], "participant_ids": [str(owner.pk)]}, 403, client)
shared = projects + post(projects, dict(draft, management_route="HYBRID", client_areas=["materials"]), 201, client)["id"] + "/"
post(shared + "link-manager/", {"manager_email": owner.email}, 200, client)
post(shared + "materials/", {"name": "Sand", "unit": "ton"}, 201, client)
post(shared + "materials/", {"name": "Sand", "unit": "ton"}, 403)
post(shared + "boq/", boq)
post(shared + "boq/", boq, 403, client)
assert manager.get(shared + "materials/").status_code == client.get(shared + "boq/").status_code == 200
assert manager.get(shared).json()["client_areas"] == ["materials"]
print("Clients can run a project alone or share it with a manager")

# The admin portal
boss, admin = account("admin", "ADMIN")
listed = admin.get(projects).json()
assert listed["count"] == 4 and {"client", "manager", "architect"} <= set(listed["results"][0])
assert admin.patch(base, {"manager": str(stranger.pk)}, format="json").status_code == 200
assert manager.get(base).status_code == 404 and other.get(base).status_code == 200
assert admin.patch(own, {"manager": str(owner.pk)}, format="json").status_code == 400
assert admin.patch(own + "set-management-route/", {"management_route": "CONTRACTOR", "manager_email": owner.email}, format="json").status_code == 200
assert manager.get(own).status_code == 200
post(own + "materials/", {"name": "Sand", "unit": "ton"}, 403, client)
print("Admins see every project and can reassign it")
