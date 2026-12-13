from django.db import migrations


def repair_photo_urls(apps, schema_editor):
    DietPlan = apps.get_model("gym", "DietPlan")
    DietPlanContent = apps.get_model("gym", "DietPlanContent")
    replacements = {
        "https://images.unsplash.com/photo-1536511132770-e5058c5e8f95?auto=format&fit=crop&fm=jpg&q=80&w=1800": "https://images.unsplash.com/photo-1693399991519-bef70bed19a2?auto=format&fit=crop&fm=jpg&q=80&w=1200",
        "https://images.unsplash.com/photo-1599599810694-b5ac4ddf12a7?auto=format&fit=crop&fm=jpg&q=80&w=1800": "https://cdn2.foodviva.com/static-content/food-images/snacks-recipes/roasted-makhana-masala/roasted-makhana-masala.jpg",
        "https://images.unsplash.com/photo-1505576399270-565b52d4ac71?auto=format&fit=crop&fm=jpg&q=80&w=1800": "https://images.unsplash.com/photo-1643786661490-966f1877effa?fm=jpg&q=80&w=1200",
    }
    for plan in DietPlan.objects.filter(plan_name="Week 1: Balanced Meal Ideas"):
        try:
            content = DietPlanContent.objects.get(plan_id=plan.pk)
        except DietPlanContent.DoesNotExist:
            continue
        meals = content.meals or {}
        changed = False
        for menu in meals.get("week_1", {}).values():
            for meal in menu.values() if isinstance(menu, dict) else ():
                if isinstance(meal, dict) and meal.get("image_url") in replacements:
                    meal["image_url"] = replacements[meal["image_url"]]
                    changed = True
        if changed:
            content.meals = meals
            content.save(update_fields=["meals"])


class Migration(migrations.Migration):
    dependencies = [("gym", "0014_food_specific_meal_images")]
    operations = [migrations.RunPython(repair_photo_urls, migrations.RunPython.noop)]
