"""Seed the 8 standard document categories used by the architect frontend."""
from django.db import migrations

CATEGORIES = [
    ('Design & Technical',       'Architectural drawings, structural drawings, MEP drawings, and engineer certifications.'),
    ('County / Government',       'County approvals, building permits, NCA registration, NEMA clearance.'),
    ('Legal & Ownership',         'Title deed, land ownership documents, spousal consent, succession documents.'),
    ('Financial',                 'Bill of quantities (BOQ), payment receipts, invoices, and bank statements.'),
    ('Contracts & Agreements',    'Construction contract, subcontractor agreements, variation orders.'),
    ('Reports & Certificates',    'Inspection reports, structural certificates, completion certificates.'),
    ('Insurance',                 "Contractor all-risk insurance, public liability, and workers compensation."),
    ('Warranty',                  'Structural warranty, waterproofing guarantee, appliance manuals and guarantees.'),
]


def seed_categories(apps, schema_editor):
    DocumentCategory = apps.get_model('documents', 'DocumentCategory')
    for name, description in CATEGORIES:
        DocumentCategory.objects.get_or_create(name=name, defaults={'description': description})


class Migration(migrations.Migration):

    dependencies = [
        ('documents', '0004_add_drawing_type'),
    ]

    operations = [
        migrations.RunPython(seed_categories, migrations.RunPython.noop),
    ]
