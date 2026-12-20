import uuid
from django.db import models


class CommunicationLog(models.Model):
    DIRECTION_CHOICES = [
        ('INCOMING', 'Incoming'),
        ('OUTGOING', 'Outgoing'),
        ('INTERNAL', 'Internal'),
    ]
    COMM_TYPE_CHOICES = [
        ('LETTER',           'Letter'),
        ('EMAIL',            'Email'),
        ('SITE_INSTRUCTION', 'Site Instruction'),
        ('RFI',              'RFI'),
        ('MEETING_MINUTE',   'Meeting Minute'),
        ('VERBAL',           'Verbal'),
        ('OTHER',            'Other'),
    ]

    id                 = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project            = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='communications')
    date               = models.DateField()
    direction          = models.CharField(max_length=10, choices=DIRECTION_CHOICES)
    comm_type          = models.CharField(max_length=20, choices=COMM_TYPE_CHOICES)
    party              = models.CharField(max_length=200)
    subject            = models.CharField(max_length=300)
    summary            = models.TextField(blank=True, default='')
    reference          = models.CharField(max_length=100, blank=True, default='')
    is_commitment      = models.BooleanField(default=False)
    follow_up_required = models.BooleanField(default=False)
    follow_up_notes    = models.TextField(blank=True, default='')
    recorded_by        = models.CharField(max_length=200, blank=True, default='')
    created_at         = models.DateTimeField(auto_now_add=True)
    updated_at         = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']
