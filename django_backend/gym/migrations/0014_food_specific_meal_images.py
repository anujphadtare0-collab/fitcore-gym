from django.db import migrations


def add_stable_meal_ids(apps, schema_editor):
    from gym.starter_plans import WEEK_ONE_DIET_NAME, WEEK_ONE_MEALS

    DietPlan = apps.get_model("gym", "DietPlan")
    DietPlanContent = apps.get_model("gym", "DietPlanContent")
    shared_legacy_urls = {
        "https://images.unsplash.com/photo-1794468507547-1c193172d3c2?auto=format&fit=crop&fm=jpg&q=80&w=1800",
        "https://images.unsplash.com/photo-1627906296851-6d9c5e4db592?auto=format&fit=crop&fm=jpg&q=80&w=1800",
        "https://images.unsplash.com/photo-1758721217610-a5d729a319e9?auto=format&fit=crop&fm=jpg&q=80&w=1800",
        "https://images.unsplash.com/photo-1571750007475-09cc42b58613?auto=format&fit=crop&fm=jpg&q=80&w=1800",
        "https://images.unsplash.com/photo-1756383254040-d19dbc1d4cb1?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    }
    template = WEEK_ONE_MEALS["week_1"]
    for plan in DietPlan.objects.filter(plan_name=WEEK_ONE_DIET_NAME):
        try:
            content = DietPlanContent.objects.get(plan_id=plan.pk)
        except DietPlanContent.DoesNotExist:
            continue
        meals = content.meals or {}
        week = meals.get("week_1", {})
        changed = False
        for day, menu in week.items():
            if day not in template or not isinstance(menu, dict):
                continue
            for label, meal in menu.items():
                if not isinstance(meal, dict):
                    continue
                starter = template[day].get(label)
                if not starter:
                    continue
                if not meal.get("meal_id"):
                    meal["meal_id"] = starter["meal_id"]
                    changed = True
                current_image = meal.get("image_url") or ""
                if current_image in shared_legacy_urls:
                    meal["image_url"] = starter["image_url"]
                    changed = True
        if changed:
            content.meals = meals
            content.save(update_fields=["meals"])


class Migration(migrations.Migration):
    dependencies = [("gym", "0013_admin_notifications_and_settings")]
    operations = [migrations.RunPython(add_stable_meal_ids, migrations.RunPython.noop)]
