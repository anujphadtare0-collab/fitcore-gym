from django.db import migrations


VIDEOS = {
    "treadmill": (
        "https://www.youtube.com/watch?v=usScM1QZrQw",
        "Life Fitness Treadmill Tutorial - Mustang Fitness",
    ),
    "exercise-bike": (
        "https://www.youtube.com/watch?v=-_3WJ98Md8w",
        "Life Fitness Upright Bike Tutorial - Mustang Fitness",
    ),
}


def refine_tutorial_videos(apps, schema_editor):
    EquipmentCatalogEntry = apps.get_model("gym", "EquipmentCatalogEntry")
    for slug, (video_url, video_credit) in VIDEOS.items():
        EquipmentCatalogEntry.objects.filter(slug=slug).update(
            video_url=video_url,
            video_credit=video_credit,
        )


class Migration(migrations.Migration):

    dependencies = [
        ("gym", "0008_equipmentcatalogentry_video_credit_and_more"),
    ]

    operations = [
        migrations.RunPython(refine_tutorial_videos, migrations.RunPython.noop),
    ]
