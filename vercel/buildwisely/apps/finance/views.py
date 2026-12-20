from django.db import transaction
from django.utils import timezone
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from apps.projects.models import Project
from core.project_access import check_ids, runs_area
from .models import CertificatePayment, PaymentCertificate
from .serializers import CertificatePaymentSerializer, PaymentCertificateSerializer


def _next_certificate_number(project):
    existing = (
        PaymentCertificate.objects
        .filter(project=project)
        .order_by('-certificate_number')
        .values_list('certificate_number', flat=True)
        .first()
    )
    return (existing or 0) + 1


class PaymentCertificateViewSet(viewsets.ModelViewSet):
    serializer_class = PaymentCertificateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _project(self):
        project_id = self.kwargs.get('project_id')
        return Project.objects.get(pk=project_id)

    def get_queryset(self):
        return (
            PaymentCertificate.objects.filter(project=self._project())
            .select_related('project', 'milestone', 'certified_by', 'approved_by')
            .prefetch_related(
                'payments__recorded_by', 'payments__decided_by',
                'photos__boq_item', 'photos__accepted_by', 'photos__project', 'photos__certificate')
            .order_by('certificate_number')
        )

    def _check_milestone(self, project, milestone, certificate=None):
        """Certificates are cumulative, so they follow the milestone order."""
        if milestone is None or milestone.number is None:
            raise ValidationError({'detail': 'Choose the milestone this certificate is for.'})
        others = PaymentCertificate.objects.filter(project=project, milestone__isnull=False)
        if certificate:
            others = others.exclude(pk=certificate.pk)
        if others.filter(milestone__number__gte=milestone.number).exists():
            raise ValidationError({'detail': 'This milestone is already covered by a certificate.'})

    @transaction.atomic
    def perform_create(self, serializer):
        project = self._project()
        self._check_milestone(project, serializer.validated_data.get('milestone'))
        serializer.save(project=project, certificate_number=_next_certificate_number(project))

    def perform_update(self, serializer):
        instance = serializer.instance
        if instance.status != PaymentCertificate.STATUS_DRAFT:
            raise PermissionDenied("Certificate is locked. Only DRAFT certificates can be edited.")
        if 'milestone' in serializer.validated_data:
            self._check_milestone(instance.project, serializer.validated_data['milestone'], instance)
        serializer.save()

    def perform_destroy(self, instance):
        if instance.status != PaymentCertificate.STATUS_DRAFT:
            raise PermissionDenied("Only DRAFT certificates can be deleted.")
        instance.delete()

    def _locked_certificate(self):
        return get_object_or_404(
            PaymentCertificate.objects.select_for_update().filter(project=self._project()), pk=self.kwargs['pk'])

    @action(detail=True, methods=['post'], url_path='advance-status')
    @transaction.atomic
    def advance_status(self, request, project_id=None, pk=None):
        """Submit, certify (architect), then approve (client).

        Whoever runs the BOQ and certificates submits: the manager, or the client in a
        self-managed or hybrid project. An approved certificate becomes paid by itself,
        once the client and the manager agree on the payments.
        """
        cert = self._locked_certificate()
        now = timezone.now()
        step = {
            cert.STATUS_DRAFT: ('RUNNER', self._submit),
            cert.STATUS_SUBMITTED: ('ARCHITECT', self._certify),
            cert.STATUS_CERTIFIED: ('CLIENT', self._approve),
        }.get(cert.status)
        if not step:
            raise ValidationError({'detail': 'This certificate is already approved.'})
        role, advance = step
        if role == 'RUNNER':
            if not runs_area(request.user, cert.project, 'boq'):
                raise PermissionDenied('This step belongs to the person running the certificates.')
        elif request.user.role != role:
            raise PermissionDenied(f'This step belongs to the {role.lower()}.')
        advance(cert, now)
        cert.save()
        return Response(self.get_serializer(cert).data)

    def _submit(self, cert, now):
        from apps.budget.boq import boq_progress
        project = cert.project
        self._check_milestone(project, cert.milestone, cert)
        if not project.members.filter(user__role='ARCHITECT').exists():
            raise ValidationError({'detail': 'Link an architect to this project first. They certify the work.'})
        if not project.client_id:
            raise ValidationError({'detail': 'Link a client to this project first. They approve the payment.'})
        unsettled = PaymentCertificate.objects.filter(
            project=project, certificate_number__lt=cert.certificate_number,
        ).exclude(status__in=[cert.STATUS_APPROVED, cert.STATUS_PAID])
        if unsettled.exists():
            raise ValidationError({'detail': 'The previous certificate must be approved first.'})
        done = boq_progress(project)['percent']
        target = cert.milestone.target_percent
        if done < target:
            raise ValidationError({
                'detail': f'The BOQ is at {done.normalize():f}%. This certificate needs {target.normalize():f}%.'})
        self._check_photos(cert)
        cert.freeze(done)
        cert.status = cert.STATUS_SUBMITTED
        cert.submitted_at = now
        cert.return_reason = ''

    def _check_photos(self, cert):
        """The work needs at least one photo, taken on site since the last certificate."""
        earlier = [c.submitted_at for c in PaymentCertificate.objects.filter(
            project=cert.project, certificate_number__lt=cert.certificate_number, submitted_at__isnull=False)]
        photos = cert.photos.select_related('project').filter(file_type='IMAGE', boq_item__isnull=False)
        if not photos:
            raise ValidationError({'detail': 'Add a site photo of the work to this certificate first.'})
        recent = [p for p in photos if not earlier or p.uploaded_at > max(earlier)]
        if not recent:
            raise ValidationError({'detail': 'These photos are older than the previous certificate. Add a new one.'})
        if any(p.proof_status() in ('VERIFIED', 'ACCEPTED') for p in recent):
            return
        if cert.project.site_latitude is None:
            raise ValidationError({'detail': (
                'The site location is not set, so no photo can be verified. The client sets it on the project overview.')})
        raise ValidationError({'detail': (
            'None of these photos is verified. Take one on site with the app camera and location on, '
            'or ask the architect to accept one.')})

    def _certify(self, cert, now):
        if not cert.is_frozen:  # Submitted before milestones existed.
            from apps.budget.boq import boq_progress
            cert.freeze(boq_progress(cert.project)['percent'])
        cert.status = cert.STATUS_CERTIFIED
        cert.certified_at = now
        cert.certified_by = self.request.user

    def _approve(self, cert, now):
        cert.status = cert.STATUS_APPROVED
        cert.approved_at = now
        cert.approved_by = self.request.user
        cert.settle(now)  # Nothing may be due, for example after a correction.

    def _reply(self, cert):
        return Response(self.get_serializer(self.get_queryset().get(pk=cert.pk)).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def photos(self, request, project_id=None, pk=None):
        """Add a project photo to a draft certificate, or take it off."""
        from apps.media_gallery.models import MediaFile
        cert = self._locked_certificate()
        if cert.status != cert.STATUS_DRAFT:
            raise ValidationError({'detail': 'Photos can only change while the certificate is a draft.'})
        check_ids(MediaFile, cert.project, [request.data.get('photo')])
        photo = MediaFile.objects.get(pk=request.data['photo'])
        if photo.file_type != MediaFile.FileType.IMAGE:
            raise ValidationError({'detail': 'Choose a photo, not a video.'})
        if photo.certificate_id not in (None, cert.pk):
            raise ValidationError({'detail': 'This photo already supports another certificate.'})
        remove = request.data.get('remove') is True
        if not remove and not photo.boq_item_id:
            raise ValidationError({'detail': 'Choose the BOQ item this photo shows first.'})
        photo.certificate = None if remove else cert
        if remove:
            photo.accepted_by, photo.accepted_reason = None, ''
        photo.save(update_fields=['certificate', 'accepted_by', 'accepted_reason'])
        return self._reply(cert)

    @action(detail=True, methods=['post'], url_path='payments')
    @transaction.atomic
    def record_payment(self, request, project_id=None, pk=None):
        """The client enters a payment they made outside the system."""
        # One payment at a time per project, so a reference cannot be used twice.
        project = Project.objects.select_for_update().get(pk=self._project().pk)
        cert = self._locked_certificate()
        if request.user.role != 'CLIENT':
            raise PermissionDenied('Only the client records payments.')
        if cert.status != cert.STATUS_APPROVED:
            raise ValidationError({'detail': 'Payments can be recorded once the certificate is approved, until it is paid.'})
        form = CertificatePaymentSerializer(data=request.data, context=self.get_serializer_context())
        form.is_valid(raise_exception=True)
        data = form.validated_data
        left = cert.left_to_pay()
        if data['amount'] > left:
            raise ValidationError({'detail': f'Only KES {left:,.2f} is left to pay on this certificate.'})
        if data.get('reference') and CertificatePayment.objects.filter(
            certificate__project=project, reference=data['reference'],
        ).exclude(status=CertificatePayment.NOT_RECEIVED).exists():
            raise ValidationError({'detail': 'This reference was already used on this project.'})
        alone = project.management_route == Project.ManagementRoute.SELF
        if alone and not (data.get('receipt') and data.get('paid_to', '').strip()):
            raise ValidationError({'detail': (
                'Nobody else confirms payments on a self-managed project, so enter who was paid and add the receipt.')})
        form.save(certificate=cert, recorded_by=request.user,
                  status=CertificatePayment.CLIENT_ONLY if alone else CertificatePayment.WAITING)
        cert.settle(timezone.now())
        cert.save()
        return self._reply(cert)

    def _waiting_payment(self, cert, payment_id):
        payment = get_object_or_404(cert.payments.all(), pk=payment_id)
        if payment.status != CertificatePayment.WAITING:
            raise ValidationError({'detail': 'This payment was already decided.'})
        return payment

    @action(detail=True, methods=['delete'], url_path='payments/(?P<payment_id>[0-9a-f-]{36})')
    @transaction.atomic
    def withdraw_payment(self, request, project_id=None, pk=None, payment_id=None):
        """The client removes an entry they got wrong, before the manager decides."""
        cert = self._locked_certificate()
        if request.user.role != 'CLIENT':
            raise PermissionDenied('Only the client can remove a payment they entered.')
        self._waiting_payment(cert, payment_id).delete()
        return self._reply(cert)

    def _decide_payment(self, payment_id, status, reason=''):
        cert = self._locked_certificate()
        if self.request.user.role != 'MANAGER':
            raise PermissionDenied('Only the manager can say whether the payment arrived.')
        payment = self._waiting_payment(cert, payment_id)
        payment.status, payment.reason = status, reason
        payment.decided_by, payment.decided_at = self.request.user, timezone.now()
        payment.save()
        cert.settle(payment.decided_at)
        cert.save()
        return self._reply(cert)

    @action(detail=True, methods=['post'], url_path='payments/(?P<payment_id>[0-9a-f-]{36})/confirm')
    @transaction.atomic
    def confirm_payment(self, request, project_id=None, pk=None, payment_id=None):
        return self._decide_payment(payment_id, CertificatePayment.RECEIVED)

    @action(detail=True, methods=['post'], url_path='payments/(?P<payment_id>[0-9a-f-]{36})/reject')
    @transaction.atomic
    def reject_payment(self, request, project_id=None, pk=None, payment_id=None):
        reason = str(request.data.get('reason') or '').strip()
        if not reason:
            raise ValidationError({'detail': 'Say what is wrong, so the client can check.'})
        return self._decide_payment(payment_id, CertificatePayment.NOT_RECEIVED, reason)

    @action(detail=True, methods=['post'], url_path='return')
    @transaction.atomic
    def return_to_manager(self, request, project_id=None, pk=None):
        """The person whose decision is due sends the certificate back with a reason."""
        cert = self._locked_certificate()
        role = {cert.STATUS_SUBMITTED: 'ARCHITECT', cert.STATUS_CERTIFIED: 'CLIENT'}.get(cert.status)
        if request.user.role != role:
            raise PermissionDenied('This certificate is not waiting for your decision.')
        reason = (request.data.get('reason') or '').strip()
        if not reason:
            raise ValidationError({'detail': 'Give a reason so the manager knows what to fix.'})
        cert.unfreeze()
        cert.status = cert.STATUS_DRAFT
        cert.return_reason = reason
        cert.submitted_at = cert.certified_at = cert.certified_by = None
        cert.save()
        return Response(self.get_serializer(cert).data)
