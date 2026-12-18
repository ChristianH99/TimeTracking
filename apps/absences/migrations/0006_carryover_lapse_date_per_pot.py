"""A lapse date per pot instead of one per row.

The single ``forfeited_on`` marked the whole row done after the first lapse, so
the employer's extra days never lapsed on their own later deadline. Existing
rows keep what they recorded: each pot that lost days gets the row's date, and a
pot that lost nothing stays open, which is exactly the row the old run skipped.
"""

from decimal import Decimal

from django.db import migrations, models


def split_dates(apps, schema_editor):
    LeaveCarryOver = apps.get_model("absences", "LeaveCarryOver")
    for row in LeaveCarryOver.objects.exclude(forfeited_on=None):
        if Decimal(row.forfeited_statutory) > 0:
            row.forfeited_statutory_on = row.forfeited_on
        if Decimal(row.forfeited_employer) > 0:
            row.forfeited_employer_on = row.forfeited_on
        row.save(update_fields=["forfeited_statutory_on", "forfeited_employer_on"])


def join_dates(apps, schema_editor):
    LeaveCarryOver = apps.get_model("absences", "LeaveCarryOver")
    for row in LeaveCarryOver.objects.all():
        dates = [d for d in (row.forfeited_statutory_on, row.forfeited_employer_on) if d]
        if dates:
            row.forfeited_on = max(dates)
            row.save(update_fields=["forfeited_on"])


class Migration(migrations.Migration):

    dependencies = [
        ("absences", "0005_alter_absence_status"),
    ]

    operations = [
        migrations.AddField(
            model_name="leavecarryover",
            name="forfeited_statutory_on",
            field=models.DateField(blank=True, null=True, verbose_name="statutory days lost on"),
        ),
        migrations.AddField(
            model_name="leavecarryover",
            name="forfeited_employer_on",
            field=models.DateField(blank=True, null=True, verbose_name="extra days lost on"),
        ),
        migrations.RunPython(split_dates, join_dates),
        migrations.RemoveField(model_name="leavecarryover", name="forfeited_on"),
    ]
