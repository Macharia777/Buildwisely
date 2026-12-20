"""Same-origin account, project workspace and messaging endpoints."""
from django.conf import settings
from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.authentication import views
from apps.documents.views import DocumentCategoryViewSet
from apps.projects.views import PublicStatsView
from core.project_access import workspace_router
from portal_files import serve_file
from portal_projects import PortalConversations, PortalProjects, PortalUsers


# Only mount nested module routes. Every one uses the same project guard,
# even when the original module declares its own permission_classes.
workspace = workspace_router([app for app in settings.PROJECT_APPS if app not in ("projects", "messaging")])
users = SimpleRouter()
users.register("", PortalUsers, basename="users")


urlpatterns = [
    path("api/public/stats/", PublicStatsView.as_view(throttle_classes=[])),
    path("api/files/<str:token>/", serve_file),
    path("api/users/", include(users.urls)),
    path("api/auth/register/", views.RegisterView.as_view()),
    path("api/auth/login/", views.LoginView.as_view()),
    path("api/auth/logout/", views.LogoutView.as_view()),
    path("api/auth/me/", views.MeView.as_view()),
    path("api/auth/token/refresh/", views.RefreshTokenView.as_view()),
    path("api/auth/change-password/", views.ChangePasswordView.as_view()),
    path("api/projects/", PortalProjects.as_view({"get": "list", "post": "create"})),
    path("api/projects/<uuid:pk>/", PortalProjects.as_view({"get": "retrieve", "patch": "partial_update"})),
    path("api/projects/", include(workspace.urls)),
    path("api/documents/categories/", DocumentCategoryViewSet.as_view({"get": "list"})),
    path("api/messages/conversations/", PortalConversations.as_view({"get": "list"})),
    path("api/messages/conversations/create/", PortalConversations.as_view({"post": "create_conversation"})),
    path("api/messages/conversations/<uuid:pk>/messages/", PortalConversations.as_view({"get": "messages"})),
    path("api/messages/conversations/<uuid:pk>/send/", PortalConversations.as_view({"post": "send"})),
]

urlpatterns.append(path("api/projects/<uuid:pk>/payment-details/", PortalProjects.as_view({
    "get": "payment_details", "put": "payment_details"})))
for route, method, action in [
    ("submit_budget", "post", "submit_budget"),
    ("approve_budget", "post", "approve_budget"),
    ("request_budget_changes", "post", "request_budget_changes"),
    ("start_project", "post", "start_project"),
    ("set-management-route", "patch", "set_management_route"),
    ("set-overheads-allowance", "patch", "set_overheads_allowance"),
    ("link-client", "post", "link_client"),
    ("link-architect", "post", "link_architect"),
    ("link-manager", "post", "link_manager"),
    ("set-site-location", "patch", "set_site_location"),
    ("cost-summary", "get", "cost_summary"),
]:
    urlpatterns.append(path(f"api/projects/<uuid:pk>/{route}/", PortalProjects.as_view({method: action})))
