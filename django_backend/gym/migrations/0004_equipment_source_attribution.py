from django.db import migrations


SOURCES = {
    "exercise-bike": "https://commons.wikimedia.org/wiki/File:Stationary_bikes_at_a_gym.jpg",
    "cable-crossover": "https://commons.wikimedia.org/wiki/File:Personal_Training_at_a_Gym_-_Cable_Crossover.JPG",
    "dumbbells": "https://commons.wikimedia.org/wiki/File:Dumbells_and_free_weights_in_a_gym.jpg",
}


def correct_source_links(apps, schema_editor):
    Entry = apps.get_model("gym", "EquipmentCatalogEntry")
    for slug, source in SOURCES.items():
        Entry.objects.filter(slug=slug).update(image_source=source)


class Migration(migrations.Migration):
    dependencies = [("gym", "0003_equipmentcatalogentry")]

    operations = [migrations.RunPython(correct_source_links, migrations.RunPython.noop)]
