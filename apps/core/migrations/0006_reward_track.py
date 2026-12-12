from django.db import migrations, models
import django.db.models.deletion


def backfill_track(apps, schema_editor):
    """Prêmios antigos: o nível vem da rodada em que foram escolhidos; senão da inscrição mais recente do casal."""
    Reward = apps.get_model("core", "CoupleReward")
    Choice = apps.get_model("core", "RewardChoice")
    Enrollment = apps.get_model("core", "TrackEnrollment")
    for r in Reward.objects.filter(track__isnull=True):
        choice = Choice.objects.filter(couple_reward=r).select_related("round__enrollment").first()
        track_id = choice.round.enrollment.track_id if choice else None
        if track_id is None:
            e = Enrollment.objects.filter(couple_id=r.couple_id).order_by("-created_at").first()
            track_id = e.track_id if e else None
        if track_id is not None:
            r.track_id = track_id
            r.save(update_fields=["track"])


class Migration(migrations.Migration):

    dependencies = [("core", "0005_reward_level_number")]

    operations = [
        migrations.AddField(
            model_name="couplereward",
            name="track",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="core.track"),
        ),
        migrations.RunPython(backfill_track, migrations.RunPython.noop),
    ]
