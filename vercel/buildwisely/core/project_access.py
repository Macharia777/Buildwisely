"""Who may do what inside a project. Shared by the local API and the hosted portals.

Every project-scoped route goes through WorkspaceAccess, so membership is checked
even for list, aggregate and create actions that never call get_object().
"""
from importlib import import_module
from uuid import UUID

from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import SAFE_METHODS
from rest_framework.routers import SimpleRouter

from apps.projects.models import Project


def projects_for(user):
    if user.role == 'MANAGER':
        return Project.objects.filter(manager=user)
    if user.role == 'CLIENT':
        return Project.objects.filter(client=user)
    if user.role == 'ARCHITECT':
        return Project.objects.filter(members__user=user)
    if user.role == 'ADMIN':
        return Project.objects.all()
    return Project.objects.none()


def check_ids(model, project, ids):
    """Reject references to records of another project."""
    if not isinstance(ids, list):
        raise ValidationError('Expected a list of project records.')
    try:
        keys = {UUID(str(value)) for value in ids}
    except ValueError:
        raise ValidationError('Invalid project record.')
    if keys and model.objects.filter(project=project, pk__in=keys).count() != len(keys):
        raise ValidationError('Select records from this project.')


# The area of work each module belongs to. Modules left out are shared by everyone.
MODULE_AREA = {
    'budget': 'costs', 'budget-items': 'costs', 'budget-expenses': 'costs',
    'overheads': 'costs', 'payments': 'costs',
    'boq': 'boq', 'certificates': 'boq', 'milestones': 'boq',
    'materials': 'materials', 'material-allocations': 'materials',
    'material-movements': 'materials', 'grns': 'materials',
    'labourers': 'labour', 'sign-ins': 'labour', 'wages': 'labour',
    'subcontractors': 'contracts', 'contracts': 'contracts',
    'variations': 'contracts', 'communications': 'contracts',
    'phases': 'site', 'program-tasks': 'site', 'tasks': 'site', 'site-reports': 'site',
    'qa-checklists': 'site', 'qa-items': 'site', 'risks': 'site', 'near-misses': 'site',
    'accidents': 'site', 'ppe': 'site', 'design-reviews': 'site',
}


def client_runs(project, area):
    """Whether the client, not the manager, does the work in this area."""
    route = Project.ManagementRoute
    return project.management_route == route.SELF or (
        project.management_route == route.HYBRID and area in project.client_areas)


def runs_area(user, project, area):
    if user.role == 'CLIENT':
        return project.client_id == user.id and client_runs(project, area)
    if user.role == 'MANAGER':
        return project.manager_id == user.id and not client_runs(project, area)
    # Admins can correct records, but never the money or the certificates.
    return user.role == 'ADMIN' and area not in ('costs', 'boq')


def shares_work(user, project):
    """A client who runs all or part of the project sees everything the manager sees."""
    return user.role == 'CLIENT' and project.client_id == user.id and any(
        client_runs(project, area) for area in Project.AREAS)


# What clients and architects may do, as module: actions. 'read' means every safe
# request. Anything else needs the person to run that area of the project.
ROLE_ACCESS = {
    'CLIENT': {
        'phases': {'read', 'approve'},
        'milestones': {'read'},
        'budget': {'read'},
        'budget-items': {'read', 'approve', 'reject'},
        'budget-expenses': {'read', 'approve', 'reject'},
        'boq': {'read'},
        'certificates': {'read', 'advance_status', 'return_to_manager', 'record_payment', 'withdraw_payment'},
        'cost-reviews': {'read', 'create', 'mark'},
        'materials': {'reconciliation'},
        'documents': {'read', 'upload'},
        'media': {'read', 'upload_image'},
    },
    'ARCHITECT': {
        'phases': {'read'},
        'milestones': {'read'},
        'program-tasks': {'read'},
        'boq': {'read'},
        'certificates': {'read', 'advance_status', 'return_to_manager'},
        'design-reviews': {'read', 'create', 'update', 'partial_update', 'destroy'},
        'documents': {'read', 'upload', 'share'},
        'media': {'read', 'accept'},
    },
    'MANAGER': {
        # The manager is the one paid, whoever prepares the certificates.
        'certificates': {'confirm_payment', 'reject_payment'},
    },
}


class WorkspaceAccess:
    """Mixed in front of every project-scoped viewset by workspace_router()."""

    pagination_class = None  # Totals and pickers need the whole project.

    def check_permissions(self, request):
        super().check_permissions(request)
        self.project = get_object_or_404(projects_for(request.user), pk=self.kwargs['project_id'])
        module = self.basename.removeprefix('project-')
        read = request.method in SAFE_METHODS
        self.check_role(request.user, module, read)
        if self.action in ('assign_workers', 'workers'):
            raise PermissionDenied()
        if 'material_id' in self.kwargs:
            from apps.procurement.models import Material
            get_object_or_404(Material, project=self.project, pk=self.kwargs['material_id'])
        if 'checklist_id' in self.kwargs:
            from apps.quality.models import QAChecklist
            get_object_or_404(QAChecklist, project=self.project, pk=self.kwargs['checklist_id'])
        if not read:
            self.check_related_records(request, module)

    def check_role(self, user, module, read):
        allowed = ROLE_ACCESS.get(user.role, {}).get(module, set())
        if self.action in allowed or (read and 'read' in allowed):
            return
        if user.role == 'ARCHITECT':
            raise PermissionDenied()
        if module == 'phases' and self.action == 'approve':
            raise PermissionDenied('Only the client can approve a phase.')
        if user.role == 'CLIENT' and not shares_work(user, self.project):
            raise PermissionDenied()
        area = MODULE_AREA.get(module)
        if read:
            return
        if area is None:
            # Files and reports are open to both, but only a self-managing
            # client may change or delete what others added.
            own = self.project.management_route == Project.ManagementRoute.SELF
            if user.role == 'CLIENT' and not own and self.action not in ('create', 'upload_video', 'generate'):
                raise PermissionDenied()
        elif not runs_area(user, self.project, area):
            other = 'client' if user.role == 'MANAGER' else 'manager'
            raise PermissionDenied(f'{Project.AREAS[area]} is run by the {other} on this project.')

    def check_related_records(self, request, module):
        from apps.media_gallery.models import MediaFile
        from apps.program.models import ProgramTask
        if module == 'program-tasks' and self.action in ('dependencies', 'remove_dependency'):
            get_object_or_404(ProgramTask, project=self.project, pk=self.kwargs['pk'])
        if self.action == 'reorder':
            return
        data = request.data
        if not hasattr(data, 'get'):
            raise ValidationError('Expected an object.')
        if any(data.get(key) for key in ('assigned_workers', 'client_approval', 'client_approval_note')):
            raise PermissionDenied()
        if data.get('predecessor'):
            check_ids(ProgramTask, self.project, [data['predecessor']])
        for field in ('photo_ids', 'media_file_ids'):
            if field in data:
                check_ids(MediaFile, self.project, data[field])

    def get_serializer(self, *args, **kwargs):
        serializer = super().get_serializer(*args, **kwargs)
        if 'data' in kwargs:
            # Restrict writable foreign keys (labourer, BOQ item, phase, etc.)
            # before validation, including partial updates to an existing row.
            fields = getattr(serializer, 'child', serializer).fields
            for name, field in fields.items():
                if name in ('project', 'paid_by', 'assigned_workers', 'client_approval', 'client_approval_note'):
                    field.read_only = True
                    field.required = False
                elif isinstance(field, serializers.PrimaryKeyRelatedField) and field.queryset is not None:
                    if hasattr(field.queryset.model, 'project_id'):
                        field.queryset = field.queryset.filter(project=self.project)
        return serializer

    def get_queryset(self):
        qs = super().get_queryset()
        own = self.project.management_route == Project.ManagementRoute.SELF
        if self.basename == 'project-documents' and self.request.user.role == 'CLIENT' and not own:
            qs = qs.filter(shared_with_client=True)
        return qs

    def _project(self):
        return self.project


def workspace_router(app_names):
    """Mount each app's project_urls behind the same project guard."""
    router = SimpleRouter()
    for app in app_names:
        for prefix, viewset, basename in import_module(f'apps.{app}.project_urls').router.registry:
            guarded = type('Guarded' + viewset.__name__, (WorkspaceAccess, viewset), {})
            router.register(prefix, guarded, basename=basename)
    return router
