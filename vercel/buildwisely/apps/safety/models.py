import uuid
from django.db import models


class NearMiss(models.Model):
    HAZARD_CHOICES = [
        ('SLIP_TRIP',       'Slip / Trip'),
        ('FALLING_OBJECT',  'Falling Object'),
        ('ELECTRICAL',      'Electrical'),
        ('MACHINERY',       'Machinery'),
        ('CHEMICAL',        'Chemical'),
        ('OTHER',           'Other'),
    ]
    SEVERITY_CHOICES = [
        ('LOW',    'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH',   'High'),
    ]
    STATUS_CHOICES = [
        ('OPEN',   'Open'),
        ('CLOSED', 'Closed'),
    ]

    id                 = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project            = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='near_misses')
    date               = models.DateField()
    location           = models.CharField(max_length=200)
    description        = models.TextField()
    hazard_type        = models.CharField(max_length=20, choices=HAZARD_CHOICES)
    severity_potential = models.CharField(max_length=6, choices=SEVERITY_CHOICES)
    action_taken       = models.TextField(blank=True, default='')
    reported_by        = models.CharField(max_length=200)
    status             = models.CharField(max_length=6, choices=STATUS_CHOICES, default='OPEN')
    photos             = models.ManyToManyField(
        'media_gallery.MediaFile', blank=True, related_name='near_misses',
    )
    created_at         = models.DateTimeField(auto_now_add=True)
    updated_at         = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f'Near-miss {self.date} — {self.location}'


class AccidentReport(models.Model):
    SEVERITY_CHOICES = [
        ('FIRST_AID',          'First Aid'),
        ('MEDICAL_TREATMENT',  'Medical Treatment'),
        ('LOST_TIME',          'Lost Time Injury'),
        ('FATALITY',           'Fatality'),
    ]
    STATUS_CHOICES = [
        ('REPORTED',      'Reported'),
        ('INVESTIGATING', 'Investigating'),
        ('CLOSED',        'Closed'),
    ]

    id                 = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project            = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='accidents')
    date               = models.DateField()
    time               = models.TimeField(null=True, blank=True)
    location           = models.CharField(max_length=200)
    description        = models.TextField()
    injured_party      = models.CharField(max_length=200, blank=True, default='')
    labourer           = models.ForeignKey(
        'labour.Labourer', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='accidents',
    )
    injury_type        = models.TextField(blank=True, default='')
    severity           = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    immediate_action   = models.TextField(blank=True, default='')
    root_cause         = models.TextField(blank=True, default='')
    corrective_action  = models.TextField(blank=True, default='')
    reported_by        = models.CharField(max_length=200)
    status             = models.CharField(max_length=13, choices=STATUS_CHOICES, default='REPORTED')
    photos             = models.ManyToManyField(
        'media_gallery.MediaFile', blank=True, related_name='accidents',
    )
    created_at         = models.DateTimeField(auto_now_add=True)
    updated_at         = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f'Accident {self.date} — {self.location}'


class PPEIssue(models.Model):
    ITEM_CHOICES = [
        ('HELMET',         'Helmet'),
        ('BOOTS',          'Boots'),
        ('GLOVES',         'Gloves'),
        ('HARNESS',        'Harness'),
        ('HI_VIS',         'Hi-Vis Vest'),
        ('GOGGLES',        'Goggles'),
        ('EAR_PROTECTION', 'Ear Protection'),
        ('MASK',           'Mask / Respirator'),
        ('OTHER',          'Other'),
    ]
    CONDITION_CHOICES = [
        ('NEW',  'New'),
        ('GOOD', 'Good'),
        ('WORN', 'Worn'),
    ]

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project    = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='ppe_issues')
    item_type  = models.CharField(max_length=15, choices=ITEM_CHOICES)
    issued_to  = models.CharField(max_length=200)
    labourer   = models.ForeignKey(
        'labour.Labourer', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='ppe_issues',
    )
    quantity   = models.PositiveIntegerField(default=1)
    issue_date = models.DateField()
    condition  = models.CharField(max_length=4, choices=CONDITION_CHOICES, default='NEW')
    notes      = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-issue_date', '-created_at']

    def __str__(self):
        return f'{self.item_type} → {self.issued_to} ({self.issue_date})'
