from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0010_workspace_ai_limits"),
    ]

    operations = [
        migrations.AddField(
            model_name="task",
            name="send_back_count",
            field=models.PositiveIntegerField(default=0),
        ),
    ]
