from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('projects', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='project',
            name='status',
            field=models.CharField(choices=[('DRAFT', 'Draft'), ('PENDING_BUDGET_APPROVAL', 'Pending Budget Approval'), ('CHANGES_REQUESTED', 'Changes Requested'), ('BUDGET_APPROVED', 'Budget Approved'), ('IN_PROGRESS', 'In Progress'), ('COMPLETED', 'Completed'), ('ON_HOLD', 'On Hold'), ('CANCELLED', 'Cancelled')], default='DRAFT', max_length=40),
        ),
        migrations.AddField(
            model_name='project',
            name='approved_initial_budget_total',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
        migrations.AddField(
            model_name='project',
            name='budget_approval_status',
            field=models.CharField(choices=[('DRAFT', 'Draft'), ('SUBMITTED', 'Submitted'), ('CHANGES_REQUESTED', 'Changes Requested'), ('APPROVED', 'Approved')], default='DRAFT', max_length=30),
        ),
        migrations.AddField(
            model_name='project',
            name='budget_approved_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='project',
            name='budget_rejected_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='project',
            name='budget_rejection_comment',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='project',
            name='budget_revision_notes',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='project',
            name='budget_submitted_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddIndex(
            model_name='project',
            index=models.Index(fields=['budget_approval_status'], name='projects_pr_budget__67f3f9_idx'),
        ),
    ]
