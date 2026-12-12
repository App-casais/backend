from django.db import migrations, models
import django.db.models.deletion


def drop_generic(apps, schema_editor):
    """As 6 sugestões genéricas antigas saem; o catálogo por nível/fase vem do seed."""
    apps.get_model("core", "RewardSuggestion").objects.filter(code__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [("core", "0006_reward_track")]

    operations = [
        migrations.AddField(model_name="rewardsuggestion", name="code", field=models.CharField(max_length=32, null=True, unique=True)),
        migrations.AddField(model_name="rewardsuggestion", name="track", field=models.ForeignKey(
            null=True, on_delete=django.db.models.deletion.CASCADE, related_name="reward_suggestions", to="core.track")),
        migrations.AddField(model_name="rewardsuggestion", name="level_number", field=models.PositiveSmallIntegerField(null=True)),
        migrations.AddField(model_name="rewardsuggestion", name="position", field=models.PositiveSmallIntegerField(default=1)),
        migrations.AddField(model_name="rewardsuggestion", name="description", field=models.CharField(blank=True, default="", max_length=255)),
        migrations.AlterModelOptions(name="rewardsuggestion", options={"ordering": ["track_id", "level_number", "position"]}),
        migrations.RunPython(drop_generic, migrations.RunPython.noop),
    ]
