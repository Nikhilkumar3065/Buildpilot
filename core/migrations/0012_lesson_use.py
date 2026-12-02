import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0011_task_send_back_count"),
    ]

    operations = [
        migrations.CreateModel(
            name="LessonUse",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("delivered_at", models.DateTimeField(auto_now_add=True)),
                ("origin_bug", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="lesson_uses", to="core.bugreport")),
                ("run", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="lesson_uses", to="core.airun")),
            ],
            options={
                "constraints": [models.UniqueConstraint(fields=("run", "origin_bug"), name="unique_lesson_use_per_run")],
            },
        ),
    ]
