from django.db import migrations


def seed_distinct_weekly_menus(apps, schema_editor):
    DietPlan = apps.get_model("gym", "DietPlan")
    DietPlanContent = apps.get_model("gym", "DietPlanContent")
    plan = DietPlan.objects.filter(plan_name="Week 1: Balanced Meal Ideas").first()
    if not plan:
        return
    content = DietPlanContent.objects.filter(plan_id=plan.pk).first()
    if not content:
        return
    week = (content.meals or {}).get("week_1", {})
    if len(week) != 7:
        return
    menus = list(week.values())
    # Only replace the original repeated starter menu. Preserve all plans that
    # an administrator has customized.
    if not menus or not all(menu == menus[0] for menu in menus[1:]):
        return
    if not all(isinstance(value, str) for value in menus[0].values()):
        return
    from gym.starter_plans import WEEK_ONE_MEALS
    content.meals = WEEK_ONE_MEALS
    content.save(update_fields=["meals"])


class Migration(migrations.Migration):
    dependencies = [("gym", "0010_fitcore_membership_plans")]
    operations = [migrations.RunPython(seed_distinct_weekly_menus, migrations.RunPython.noop)]
