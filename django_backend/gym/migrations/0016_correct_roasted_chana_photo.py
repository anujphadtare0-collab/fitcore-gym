from django.db import migrations


ROASTED_CHANA_IMAGE = "https://images.healthshots.com/healthshots/en/uploads/2022/09/19165004/roasted-chana-1600x900.jpg"
ROASTED_CHANA_SOURCE = "https://www.healthshots.com/healthy-eating/superfoods/5-health-benefits-of-snacking-on-roasted-chana/"
OLD_STARTER_IMAGE = "https://images.unsplash.com/photo-1601050690597-df0568f70950"


def correct_seeded_roasted_chana(apps, schema_editor):
    DietPlan = apps.get_model("gym", "DietPlan")
    DietPlanContent = apps.get_model("gym", "DietPlanContent")

    for plan in DietPlan.objects.all().iterator():
        try:
            content = DietPlanContent.objects.get(plan_id=plan.pk)
        except DietPlanContent.DoesNotExist:
            continue

        meals = content.meals or {}
        changed = False
        for week in meals.values():
            if not isinstance(week, dict):
                continue
            for menu in week.values():
                if not isinstance(menu, dict):
                    continue
                for meal in menu.values():
                    if not isinstance(meal, dict) or (meal.get("food_name") or "").strip().casefold() != "roasted chana":
                        continue
                    image_url = meal.get("image_url") or meal.get("image_path") or ""
                    # Keep gym-uploaded/custom photos intact; replace the old
                    # starter photo (or a missing photo) for this exact dish.
                    if not image_url or image_url.startswith(OLD_STARTER_IMAGE):
                        meal["image_url"] = ROASTED_CHANA_IMAGE
                        meal.pop("image_path", None)
                        meal["image_credit"] = "HealthShots / Shutterstock"
                        meal["image_source"] = ROASTED_CHANA_SOURCE
                        changed = True
        if changed:
            content.meals = meals
            content.save(update_fields=["meals"])


class Migration(migrations.Migration):
    dependencies = [("gym", "0015_repair_starter_photo_urls")]
    operations = [migrations.RunPython(correct_seeded_roasted_chana, migrations.RunPython.noop)]
