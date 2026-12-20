from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.projects.models import Project
from .models import ProgramTask, TaskDependency
from .serializers import ProgramTaskSerializer, TaskDependencySerializer


def propagate_dates(project_id):
    """
    Full-reset forward pass:
    1. Prefetch approved variation time impacts (avoids N+1 in effective_duration_days).
    2. Reset every task's start_date to user_start_date (undoes any previous propagation).
    3. Topological forward pass — advance start_dates to satisfy dependency constraints,
       using effective_duration_days (base + variation impact) for end_date computation.
    4. Bulk-update only tasks whose start_date actually changed.

    The reset step is what makes undo correct: un-approving a variation reduces
    effective_end_date(A); on the next propagation B is reset to user_start_date then
    re-constrained from the smaller A.end_date — B pulls back automatically.
    """
    from apps.variations.models import Variation   # lazy — breaks circular import at module level

    tasks = {t.id: t for t in ProgramTask.objects.filter(project_id=project_id)}
    if not tasks:
        return

    # ── Step 1: prefetch variation impacts ────────────────────────────────────
    var_impacts: dict = {}
    for v in Variation.objects.filter(
        project_id=project_id, status='APPROVED', affected_task__isnull=False,
    ).exclude(time_impact_days=0):
        var_impacts[v.affected_task_id] = var_impacts.get(v.affected_task_id, 0) + v.time_impact_days

    for task in tasks.values():
        task._var_impact_cache = var_impacts.get(task.id, 0)

    # ── Step 2: reset start_dates to user-intended values ─────────────────────
    # Snapshot DB values so we know what actually changed at the end.
    original_starts = {tid: t.start_date for tid, t in tasks.items()}

    for task in tasks.values():
        if task.user_start_date is not None:
            task.start_date = task.user_start_date

    # ── Step 3: Kahn topological sort ─────────────────────────────────────────
    deps = list(TaskDependency.objects.filter(predecessor__project_id=project_id))
    adj       = {tid: [] for tid in tasks}
    in_degree = {tid: 0  for tid in tasks}
    for d in deps:
        adj[d.predecessor_id].append((d.successor_id, d.lag_days))
        in_degree[d.successor_id] += 1

    queue = [tid for tid, deg in in_degree.items() if deg == 0]
    topo  = []
    while queue:
        node = queue.pop(0)
        topo.append(node)
        for (succ_id, _) in adj[node]:
            in_degree[succ_id] -= 1
            if in_degree[succ_id] == 0:
                queue.append(succ_id)

    # ── Step 4: forward pass ──────────────────────────────────────────────────
    # task.end_date now calls effective_duration_days which reads _var_impact_cache.
    for tid in topo:
        task = tasks[tid]
        for (succ_id, lag) in adj[tid]:
            succ = tasks[succ_id]
            required = task.end_date + timedelta(days=lag + 1)
            if succ.start_date < required:
                succ.start_date = required

    # ── Step 5: persist only changed tasks ────────────────────────────────────
    now      = timezone.now()
    to_save  = [
        t for t in tasks.values()
        if t.start_date != original_starts[t.id]
    ]
    for t in to_save:
        t.updated_at = now

    if to_save:
        ProgramTask.objects.bulk_update(to_save, ['start_date', 'updated_at'])


class ProgramTaskViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class   = ProgramTaskSerializer
    pagination_class   = None  # tasks per project are bounded; pagination would break list() helper

    def _project(self):
        return Project.objects.get(pk=self.kwargs['project_id'])

    def get_queryset(self):
        return ProgramTask.objects.filter(project_id=self.kwargs['project_id'])

    def perform_create(self, serializer):
        start = serializer.validated_data.get('start_date')
        serializer.save(project=self._project(), user_start_date=start)

    def perform_update(self, serializer):
        kwargs = {}
        # When the user explicitly changes start_date, update the stored base too.
        if 'start_date' in serializer.validated_data:
            kwargs['user_start_date'] = serializer.validated_data['start_date']
        serializer.save(**kwargs)
        propagate_dates(self.kwargs['project_id'])

    def perform_destroy(self, instance):
        instance.delete()

    @action(detail=False, methods=['post'], url_path='reorder')
    def reorder(self, request, project_id=None):
        """Bulk update order. Body: [{id, order}, …]"""
        items = request.data
        if not isinstance(items, list):
            return Response({'detail': 'Expected a list of {id, order} objects.'},
                            status=status.HTTP_400_BAD_REQUEST)
        qs = ProgramTask.objects.filter(project_id=project_id)
        id_map = {str(t.id): t for t in qs}
        updated = []
        for item in items:
            task_id = str(item.get('id', ''))
            order   = item.get('order')
            if task_id not in id_map or order is None:
                return Response({'detail': f'Invalid entry: {item}'},
                                status=status.HTTP_400_BAD_REQUEST)
            task       = id_map[task_id]
            task.order = int(order)
            updated.append(task)
        ProgramTask.objects.bulk_update(updated, ['order'])
        return Response({'updated': len(updated)})

    # ── Dependencies ──────────────────────────────────────────────────────────

    @action(detail=False, methods=['get'], url_path='all-dependencies')
    def all_dependencies(self, request, project_id=None):
        """All dependencies for all tasks in this project — used by Gantt arrow overlay."""
        deps = TaskDependency.objects.filter(
            predecessor__project_id=project_id
        ).select_related('predecessor', 'successor')
        return Response(TaskDependencySerializer(deps, many=True).data)

    @action(detail=True, methods=['get', 'post'], url_path='dependencies')
    def dependencies(self, request, project_id=None, pk=None):
        """List or add predecessors for a task (the task in the URL is always the successor)."""
        task = self.get_object()
        if request.method == 'GET':
            deps = TaskDependency.objects.filter(
                successor=task
            ).select_related('predecessor', 'successor')
            return Response(TaskDependencySerializer(deps, many=True).data)

        serializer = TaskDependencySerializer(
            data=request.data,
            context={'successor': task, 'request': request},
        )
        serializer.is_valid(raise_exception=True)
        dep = serializer.save(successor=task)
        propagate_dates(project_id)
        return Response(TaskDependencySerializer(dep).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['delete'], url_path=r'dependencies/(?P<dep_id>[^/.]+)')
    def remove_dependency(self, request, project_id=None, pk=None, dep_id=None):
        dep = get_object_or_404(TaskDependency, pk=dep_id, successor_id=pk)
        dep.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
