
"""Project serializers."""
from rest_framework import serializers
from .models import Project, ProjectMember
from apps.authentication.serializers import UserSerializer
from apps.authentication.models import CustomUser


def find_person(role, email):
    """An active account looked up by exact email, so nobody can browse a directory."""
    email = serializers.EmailField().run_validation(email)
    person = CustomUser.objects.filter(role=role, is_active=True, email__iexact=email).first()
    if not person:
        raise serializers.ValidationError({'detail': f'Enter a registered {role.lower()} email.'})
    return person


class ManagementSerializer(serializers.Serializer):
    """How a project is managed: by the client, by a manager, or split by area."""

    management_route = serializers.ChoiceField(choices=Project.ManagementRoute.choices)
    client_areas = serializers.ListField(child=serializers.ChoiceField(choices=list(Project.AREAS.items())), default=list)
    manager_email = serializers.EmailField(required=False, allow_blank=True)

    def validate(self, attrs):
        route = attrs['management_route']
        picked = [area for area in Project.AREAS if area in attrs['client_areas']]
        if route == 'HYBRID' and not 0 < len(picked) < len(Project.AREAS):
            raise serializers.ValidationError(
                {'detail': 'Choose at least one area to run yourself, and leave at least one for the manager.'})
        email = attrs.pop('manager_email', '')
        return {
            'management_route': route,
            'client_areas': picked if route == 'HYBRID' else [],
            'manager': find_person('MANAGER', email) if email and route != 'SELF' else None,
        }


class SiteLocationSerializer(serializers.ModelSerializer):
    """Where the building site is."""

    class Meta:
        model = Project
        fields = ('site_latitude', 'site_longitude', 'site_radius_m')
        extra_kwargs = {name: {'required': True, 'allow_null': False} for name in ('site_latitude', 'site_longitude')}


class ArchitectField(serializers.SerializerMethodField):
    """The architect linked to a project, or null."""

    def to_representation(self, project):
        member = next((m for m in project.members.all() if m.user.role == 'ARCHITECT'), None)
        return member and {
            'id': str(member.user_id), 'name': member.user.get_full_name(), 'email': member.user.email,
        }


class ProjectListSerializer(serializers.ModelSerializer):
    """Serializer for project lists."""

    architect = ArchitectField()

    client = UserSerializer(read_only=True)
    manager = UserSerializer(read_only=True)

    class Meta:
        model = Project
        fields = [
            'id', 'name', 'description', 'status', 'location',
            'start_date', 'expected_end_date', 'total_budget',
            'completion_percentage', 'budget_approval_status', 'budget_rejection_comment',
            'budget_submitted_at', 'budget_approved_at', 'management_route', 'client_areas', 'client', 'manager', 'architect',
            'site_latitude', 'site_longitude', 'site_radius_m',
        ]


class ProjectDetailSerializer(serializers.ModelSerializer):
    """Serializer for project details."""

    client = UserSerializer(read_only=True)
    manager = UserSerializer(read_only=True)
    members = serializers.StringRelatedField(many=True, read_only=True)
    architect = ArchitectField()

    class Meta:
        model = Project
        exclude = ('payment_details', 'payment_details_changed_at')  # Not for architects. See payment_details().


class ProjectCreateSerializer(serializers.ModelSerializer):
    """A manager starts a draft, or a client starts a project and says who will run it."""

    client_email = serializers.EmailField(write_only=True, required=False)
    management_route = serializers.CharField(write_only=True, required=False)
    client_areas = serializers.ListField(write_only=True, required=False)
    manager_email = serializers.CharField(write_only=True, required=False, allow_blank=True)

    def validate(self, attrs):
        # The owner always comes from the session, never from the browser.
        user = self.context['request'].user
        email = attrs.pop('client_email', None)
        choice = {key: attrs.pop(key) for key in ('management_route', 'client_areas', 'manager_email') if key in attrs}
        if user.role == 'CLIENT':
            management = ManagementSerializer(data=choice)
            management.is_valid(raise_exception=True)
            attrs.update(management.validated_data, client=user)
        else:
            attrs['manager'] = user
        if email and user.role == 'MANAGER':
            client = CustomUser.objects.filter(role='CLIENT', is_active=True, email__iexact=email).first()
            if not client:
                raise serializers.ValidationError({'client_email': 'Enter a registered client email or leave it blank.'})
            attrs['client'] = client
        if attrs['expected_end_date'] < attrs['start_date']:
            raise serializers.ValidationError({'expected_end_date': 'End date must be on or after the start date.'})
        if attrs['total_budget'] < 0:
            raise serializers.ValidationError({'total_budget': 'Budget cannot be negative.'})
        return attrs

    def create(self, validated_data):
        from apps.phases.models import create_default_milestones
        project = super().create(validated_data)
        create_default_milestones(project)
        return project

    class Meta:
        model = Project
        fields = ('id', 'name', 'description', 'location', 'start_date',
                  'expected_end_date', 'total_budget', 'client_email',
                  'management_route', 'client_areas', 'manager_email')


class ProjectUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating projects. Budget approval only changes through its own actions."""

    class Meta:
        model = Project
        fields = ('id', 'name', 'description', 'location', 'start_date', 'expected_end_date',
                  'actual_end_date', 'status', 'current_phase', 'completion_percentage', 'client', 'manager')

    def validate(self, attrs):
        if {'client', 'manager'} & attrs.keys() and self.context['request'].user.role != 'ADMIN':
            raise serializers.ValidationError('Only an administrator can reassign a project.')
        for field, role in (('client', 'CLIENT'), ('manager', 'MANAGER')):
            if attrs.get(field) and attrs[field].role != role:
                raise serializers.ValidationError({field: f'Choose a {role.lower()} account.'})
        if attrs.get('manager') and self.instance.management_route == 'SELF':
            raise serializers.ValidationError({'manager': 'This project is self-managed. Change how it is managed first.'})
        return attrs


class ProjectStatisticsSerializer(serializers.Serializer):
    """Serializer for project stats."""

    completion_percentage = serializers.IntegerField()
    phase_count = serializers.IntegerField()

