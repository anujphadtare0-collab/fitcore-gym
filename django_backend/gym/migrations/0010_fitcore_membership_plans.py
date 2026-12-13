from django.db import migrations


PLANS = [
    ("Basic", 30, "999.00", "A flexible monthly membership to build a consistent gym routine."),
    ("Premium", 30, "1999.00", "More coaching and class access to keep your progress moving."),
    ("Annual", 365, "8999.00", "A full year of training with our best long-term value."),
    ("Performance", 30, "2499.00", "Focused coaching and a personalized approach to performance."),
]

PLAN_RENAMES = {
    "atharva": "Premium",
    "Demo Starter": "Basic",
    "Demo Performance": "Performance",
    "Demo Annual": "Annual",
    "Starter": "Basic",
}


def update_membership_plans(apps, schema_editor):
    MembershipPlan = apps.get_model("gym", "MembershipPlan")
    Member = apps.get_model("gym", "Member")
    database = schema_editor.connection.alias

    plan_values = {
        name: {"duration_days": days, "price": price, "description": description, "is_active": True}
        for name, days, price, description in PLANS
    }

    for old_name, new_name in PLAN_RENAMES.items():
        old_plan = MembershipPlan.objects.using(database).filter(name=old_name).first()
        if not old_plan:
            continue

        # Keep the existing plan row and primary key so assignments by plan ID stay valid.
        MembershipPlan.objects.using(database).filter(pk=old_plan.pk).update(
            name=new_name, **plan_values[new_name]
        )
        Member.objects.using(database).filter(membership_type=old_name).update(membership_type=new_name)

    for name, defaults in plan_values.items():
        MembershipPlan.objects.using(database).update_or_create(name=name, defaults=defaults)


class Migration(migrations.Migration):
    dependencies = [("gym", "0009_refine_equipment_tutorial_videos")]

    operations = [migrations.RunPython(update_membership_plans, migrations.RunPython.noop)]
